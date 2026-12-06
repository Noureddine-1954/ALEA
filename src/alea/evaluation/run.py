"""Reproducible, paired ALEA development and held-out experiments."""

import argparse
import csv
import json
import os
import platform
import random
import re
import resource
import statistics
import subprocess
import sys
from collections import Counter
from collections.abc import Callable
from dataclasses import asdict, dataclass, replace
from datetime import UTC, datetime
from importlib.resources import files
from itertools import islice
from pathlib import Path
from time import monotonic
from typing import Literal, Protocol, cast

from alea.agent import solve
from alea.agent.http_provider import ChatProvider, InferenceCall, inference_evidence
from alea.agent.plans import PlanError, decode_json
from alea.agent.provider import Provider, ProviderError
from alea.agent.render import render
from alea.config import load_settings
from alea.evaluation.dataset import Case, Question, check_split, load_cases
from alea.evaluation.paired import contrasts
from alea.evaluation.pilot import (
    linked_tools,
    select_operational,
    select_pilot,
    select_primary,
)
from alea.evaluation.reference import (
    DatasetName,
    ReferenceDataset,
    check_reference_split,
    load_reference,
)
from alea.evaluation.reference_scoring import score_reference
from alea.evaluation.scoring import clarification_matches, compare, ratio, wilson
from alea.mathematics.validation import MathLimitError
from alea.reasoning.artifact import runtime_signature
from alea.registry import TOOL_REGISTRY
from alea.retrieval import RetrievalResult, retrieve
from alea.retrieval.corpus import load_corpus
from alea.settings import Backend, Settings
from alea.solution import Solution

Mode = Literal["A", "B", "C", "D", "E", "D-balanced"]
MODES: tuple[Mode, ...] = ("A", "B", "C", "D", "E")
AVAILABLE_MODES: tuple[Mode, ...] = (*MODES, "D-balanced")
BASELINE_SCHEMA: dict[str, object] = {
    "type": "object",
    "properties": {
        "status": {
            "type": "string",
            "enum": ["solved", "needs_clarification", "unsupported"],
        },
        "result": {"type": "string"},
        "message": {"type": "string"},
    },
    "required": ["status", "result", "message"],
    "additionalProperties": False,
}


class Inference(Provider, Protocol):
    @property
    def calls(self) -> list[InferenceCall]: ...

    def complete(
        self,
        instructions: str,
        user_content: str,
        schema: dict[str, object],
        remaining_seconds: float | None = None,
    ) -> str: ...


@dataclass
class Prediction:
    id: str
    family: str
    chapter: str
    language: str
    mode: Mode
    repetition: int
    expected_status: str
    status: str = "validation_failed"
    result: object = None
    message: str = ""
    correct: bool | None = False
    scoring_exclusion: str | None = None
    reference_verification: str | None = None
    reference_behavior: str | None = None
    solution: object = None
    exercise: object = None
    presentation: str | None = None
    provider_diagnostic: dict[str, object] | None = None
    answer_verification: str | None = None
    clarification_correct: bool | None = None
    retrieval_recall: float | None = None
    tool_correct: bool | None = None
    parameters_correct: bool | None = None
    retrieved_sources: tuple[str, ...] = ()
    attempts: int = 0
    valid_plans: int | None = None
    execution_success: bool | None = None
    tool_calls: int = 0
    seconds: float = 0.0
    inference_seconds: float = 0.0
    transport_attempts: int = 0
    provider_calls_ok: int = 0
    provider_calls_failed: int = 0
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    reasoning_tokens: int | None = None
    request_bytes: int | None = None
    unknown_usage_attempts: int | None = None
    truncated_requests: int = 0
    difficulty: str | None = None
    generation_tokens_per_second: float | None = None
    served_models: tuple[str, ...] = ()
    retry_wait_seconds: float = 0.0
    operational_failure: str | None = None
    candidate_tools: tuple[str, ...] = ()
    context_units: int = 0
    tool_proxy_recall: float | None = None
    missing_concepts: tuple[str, ...] = ()
    missing_linked_tools: tuple[str, ...] = ()
    correction_reasons: tuple[str, ...] = ()
    failed_tool_calls: int = 0


def _direct(
    case: Question,
    provider: Inference,
    settings: Settings,
    context: RetrievalResult | None,
    prediction: Prediction,
    *,
    reference: bool,
) -> None:
    filename = "reference-answer.txt" if reference else "answer.txt"
    prompt = files("alea").joinpath("prompts", filename).read_text(encoding="utf-8")
    data: dict[str, object] = {"question": case.question, "language": case.language}
    if context:
        data["notes"] = inference_evidence(context, settings.model)
    prediction.attempts = 1
    try:
        reply = provider.complete(
            prompt,
            json.dumps(data, ensure_ascii=False),
            BASELINE_SCHEMA,
            settings.agent.max_runtime_seconds,
        )
        packet = decode_json(reply)
    except ProviderError as error:
        prediction.status, prediction.message = "backend_unavailable", str(error)
        prediction.provider_diagnostic = error.diagnostic
        return
    except MathLimitError as error:
        prediction.status, prediction.message = "resource_limit", str(error)
        return
    except (PlanError, ValueError, RecursionError):
        return
    if not isinstance(packet, dict) or set(packet) != {"status", "result", "message"}:
        return
    status, result, message = packet["status"], packet["result"], packet["message"]
    if (
        status not in ("solved", "needs_clarification", "unsupported")
        or not isinstance(result, str)
        or not isinstance(message, str)
        or (status == "solved") != bool(result.strip())
    ):
        return
    prediction.status, prediction.message = status, message
    if status == "solved":
        prediction.answer_verification = "unverified"
    prediction.result = (
        {"true": True, "false": False}.get(result, result) if result else None
    )


def _parameter_matches(actual: object, expected: object, settings: Settings) -> bool:
    if isinstance(expected, list):
        return (
            isinstance(actual, list)
            and len(actual) == len(expected)
            and all(
                _parameter_matches(a, b, settings)
                for a, b in zip(actual, expected, strict=True)
            )
        )
    return compare(actual, expected, False, settings.math)


def _planned(
    case: Question,
    provider: Inference,
    settings: Settings,
    context: RetrievalResult,
    prediction: Prediction,
) -> dict[str, object] | None:
    if prediction.mode != "E":
        settings = replace(settings, agent=replace(settings.agent, max_retries=0))
    answer = solve(
        case.question,
        settings,
        provider,
        context=context,
        include_knowledge=prediction.mode != "C",
    )
    packet = json.loads(render(answer, structured=True))
    prediction.status, prediction.message = answer.status, answer.message
    prediction.result = packet["result"]
    prediction.solution = packet["solution"]
    prediction.exercise = packet.get("exercise")
    prediction.presentation = packet.get("presentation") or answer.message
    prediction.provider_diagnostic = answer.diagnostic
    prediction.answer_verification = packet["solution"]["verification"]
    prediction.attempts = answer.attempts
    prediction.valid_plans = answer.valid_plans
    if answer.trace:
        prediction.execution_success = answer.result is not None
    prediction.tool_calls = len(answer.trace)
    prediction.failed_tool_calls = sum(bool(step.error) for step in answer.trace)
    prediction.correction_reasons = tuple(
        feedback.partition(":")[0] for feedback in answer.corrections
    )
    return next(
        (
            row
            for row in packet["trace"]
            if row["attempt"] == answer.attempts and row["step"] == answer.answer_ref
        ),
        None,
    )


def _tokens(values: list[int | None]) -> int | None:
    return (
        sum(v for v in values if v is not None)
        if values and None not in values
        else None
    )


def _infer(
    question: Question,
    mode: Mode,
    repetition: int,
    settings: Settings,
    provider: Inference,
    *,
    reference: bool = False,
) -> tuple[Prediction, dict[str, object] | None]:
    started = monotonic()
    offset = len(provider.calls)
    settings = replace(
        settings,
        app=replace(settings.app, language=question.language),
        agent=replace(settings.agent, detailed_trace=True),
    )
    prediction = Prediction(
        question.id, "", "", question.language, mode, repetition, ""
    )
    selected = None
    context = None
    if mode != "A":
        context = retrieve(
            question.question,
            settings.rag,
            tool_metadata_only=mode == "C",
            registry={} if mode == "B" else TOOL_REGISTRY,
            balanced=mode == "D-balanced",
        )
        prediction.retrieved_sources = tuple(h.concept.source_id for h in context.hits)
        prediction.candidate_tools = tuple(tool.id for tool in context.tools)
        prediction.context_units = context.context_units
    if mode in ("A", "B"):
        _direct(question, provider, settings, context, prediction, reference=reference)
    else:
        assert context is not None
        selected = _planned(question, provider, settings, context, prediction)
    calls = provider.calls[offset:]
    prediction.seconds = monotonic() - started
    prediction.inference_seconds = sum(call.seconds for call in calls)
    prediction.retry_wait_seconds = sum(call.retry_wait_seconds for call in calls)
    if prediction.status == "backend_unavailable":
        prediction.operational_failure = next(
            (
                call.operational_failure
                for call in reversed(calls)
                if call.operational_failure is not None
            ),
            "provider",
        )
    prediction.transport_attempts = sum(call.transport_attempts for call in calls)
    prediction.provider_calls_ok = sum(
        call.operational_failure is None for call in calls
    )
    prediction.provider_calls_failed = len(calls) - prediction.provider_calls_ok
    prediction.prompt_tokens = _tokens([call.prompt_tokens for call in calls])
    prediction.completion_tokens = _tokens([call.completion_tokens for call in calls])
    prediction.reasoning_tokens = _tokens([call.reasoning_tokens for call in calls])
    prediction.request_bytes = _tokens([call.prompt_bytes for call in calls])
    prediction.unknown_usage_attempts = sum(
        call.transport_attempts
        for call in calls
        if call.prompt_tokens is None or call.completion_tokens is None
    )
    prediction.truncated_requests = sum(call.truncated for call in calls)
    prediction.generation_tokens_per_second = _average(
        [call.generation_tokens_per_second for call in calls]
    )
    prediction.served_models = tuple(
        sorted({c.served_model for c in calls if c.served_model})
    )
    return prediction, selected


def predict(
    case: Case, mode: Mode, repetition: int, settings: Settings, provider: Inference
) -> Prediction:
    prediction, selected = _infer(
        Question(case.id, case.language, case.question),
        mode,
        repetition,
        settings,
        provider,
    )
    prediction.family = case.family
    prediction.difficulty = case.difficulty
    prediction.chapter = case.chapter
    prediction.expected_status = case.status
    if case.sources and mode != "A":
        prediction.retrieval_recall = len(
            set(case.sources) & set(prediction.retrieved_sources)
        ) / len(case.sources)
    if case.target_tool:
        prediction.tool_correct = (
            selected is not None and selected["tool"] == case.target_tool
        )
        if (
            selected is not None
            and prediction.tool_correct
            and case.arguments is not None
        ):
            args = selected["arguments"]
            prediction.parameters_correct = (
                isinstance(args, dict)
                and args.keys() == case.arguments.keys()
                and all(
                    _parameter_matches(args[k], v, settings)
                    for k, v in case.arguments.items()
                )
            )
    if case.status == "solved" and prediction.status == "solved":
        prediction.correct = compare(
            prediction.result, case.expected, case.approximate, settings.math
        )
    elif case.status == "needs_clarification":
        prediction.clarification_correct = prediction.status == case.status and (
            clarification_matches(prediction.message, case.clarification)
        )
        prediction.correct = bool(prediction.clarification_correct)
    else:
        prediction.correct = case.status == prediction.status
    return prediction


def _average(values: list[float | bool | None]) -> float | None:
    present = [value for value in values if value is not None]
    return sum(present) / len(present) if present else None


def metrics(rows: list[Prediction]) -> dict[str, object]:
    well_posed = [r for r in rows if r.expected_status == "solved"]
    scoped = [r for r in well_posed if r.correct is not None]
    answered = [r for r in scoped if r.status == "solved"]
    correct = sum(r.correct is True for r in answered)
    n = len(scoped)
    pending = sum(r.scoring_exclusion == "result_requires_review" for r in well_posed)
    expected_numeric = n + pending
    times = sorted(r.inference_seconds for r in rows if r.attempts)
    total_times = sorted(r.seconds for r in rows)
    repaired = [r for r in rows if r.attempts > 1]
    return {
        "questions": len(rows),
        "in_scope": n,
        "well_posed_trials": len(well_posed),
        "automatically_scored_trials": sum(r.correct is not None for r in rows),
        "exclusions": dict(
            sorted(
                Counter(
                    r.scoring_exclusion for r in rows if r.scoring_exclusion is not None
                ).items()
            )
        ),
        "completion_coverage_all_well_posed": ratio(
            sum(r.status == "solved" for r in well_posed), len(well_posed)
        ),
        "scoring_targets": expected_numeric,
        "overall_correctness_bounds": (
            ratio(correct, expected_numeric),
            ratio(correct + pending, expected_numeric),
        ),
        "scored_correct_answers": correct,
        "scored_incorrect_answers": len(answered) - correct,
        "overall_correctness": ratio(correct, n),
        "selective_accuracy": ratio(correct, len(answered)),
        "coverage": ratio(len(answered), n),
        "abstention_rate": ratio(
            sum(r.status in ("unsupported", "needs_clarification") for r in scoped), n
        ),
        "incorrect_answer_rate": ratio(len(answered) - correct, n),
        "backend_failures": sum(r.status == "backend_unavailable" for r in rows),
        "trial_statuses": dict(Counter(r.status for r in rows)),
        "operational_failures": dict(
            Counter(
                r.operational_failure for r in rows if r.operational_failure is not None
            )
        ),
        "clarification_quality": _average([r.clarification_correct for r in rows]),
        "unsupported_accuracy": _average(
            [r.correct for r in rows if r.expected_status == "unsupported"]
        ),
        "retrieval_recall": _average([r.retrieval_recall for r in rows]),
        "linked_tool_proxy_recall": _average([r.tool_proxy_recall for r in rows]),
        "mean_context_units": _average([float(r.context_units) for r in rows]),
        "tool_selection_accuracy": _average([r.tool_correct for r in rows]),
        "parameter_accuracy_given_selected_tool": _average(
            [r.parameters_correct for r in rows]
        ),
        "valid_plan_fraction": ratio(
            sum(r.valid_plans or 0 for r in rows),
            sum(r.attempts for r in rows if r.valid_plans is not None),
        ),
        "execution_success": _average([r.execution_success for r in rows]),
        "tool_calls": sum(r.tool_calls for r in rows),
        "failed_tool_calls": sum(r.failed_tool_calls for r in rows),
        "retry_frequency": ratio(sum(r.attempts > 1 for r in rows), len(rows)),
        "corrected_trials": len(repaired),
        "solved_after_correction": sum(r.status == "solved" for r in repaired),
        "scored_correct_after_correction": sum(r.correct is True for r in repaired),
        "correction_reasons": dict(
            Counter(reason for r in rows for reason in r.correction_reasons)
        ),
        "mean_total_seconds": statistics.mean(total_times) if total_times else None,
        "known_prompt_tokens": sum(r.prompt_tokens or 0 for r in rows),
        "known_completion_tokens": sum(r.completion_tokens or 0 for r in rows),
        "known_reasoning_tokens": sum(r.reasoning_tokens or 0 for r in rows),
        "trials_with_reported_reasoning": sum(
            r.reasoning_tokens is not None for r in rows
        ),
        "transport_successes": sum(r.provider_calls_ok for r in rows),
        "failed_provider_calls": sum(r.provider_calls_failed for r in rows),
        "truncated_requests": sum(r.truncated_requests for r in rows),
        "unknown_usage_attempts": sum(
            r.unknown_usage_attempts
            if r.unknown_usage_attempts is not None
            else r.transport_attempts
            if r.prompt_tokens is None or r.completion_tokens is None
            else 0
            for r in rows
        ),
        "mean_generation_tokens_per_second": _average(
            [r.generation_tokens_per_second for r in rows]
        ),
        "median_total_seconds": statistics.median(total_times) if total_times else None,
        "p95_total_seconds": total_times[(95 * len(total_times) + 99) // 100 - 1]
        if total_times
        else None,
        "retry_wait_seconds": sum(r.retry_wait_seconds for r in rows),
        "median_inference_seconds": statistics.median(times) if times else None,
        "p95_inference_seconds": times[(95 * len(times) + 99) // 100 - 1]
        if times
        else None,
        "transport_attempts": sum(r.transport_attempts for r in rows),
        "prompt_tokens": _tokens([r.prompt_tokens for r in rows if r.attempts]),
        "completion_tokens": _tokens([r.completion_tokens for r in rows if r.attempts]),
        "wilson95_correctness": wilson(correct, n)
        if n and len({r.family for r in scoped}) == n
        else None,
    }


def _git(*args: str) -> str | None:
    try:
        process = subprocess.run(
            ["git", *args], capture_output=True, text=True, check=True, timeout=5
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return process.stdout.strip()


def manifest(
    settings: Settings,
    split: str,
    fingerprint: str,
    knowledge: str,
    modes: tuple[Mode, ...],
) -> dict[str, object]:
    tree = _git("status", "--porcelain")
    return {
        "git_commit": _git("rev-parse", "HEAD") or os.environ.get("ALEA_RUN_COMMIT"),
        "git_dirty": bool(tree) if tree is not None else None,
        **runtime_signature(settings, knowledge=knowledge),
        "dataset_sha256": fingerprint,
        "split": split,
        "modes": modes,
        "evaluation_seed": settings.evaluation.seed,
        "repetitions": settings.evaluation.repetitions,
        "timestamp_utc": datetime.now(UTC).isoformat(),
        "python": sys.version,
        "platform": platform.platform(),
        "cpu": platform.processor() or platform.machine(),
        "cpu_count": os.cpu_count(),
    }


def _write_reports(
    output: Path, rows: list[Prediction], metadata: dict[str, object]
) -> None:
    grouped = {
        mode: metrics([r for r in rows if r.mode == mode])
        for mode in AVAILABLE_MODES
        if any(r.mode == mode for r in rows)
    }
    seed = metadata["evaluation_seed"]
    assert type(seed) is int
    paired = contrasts(rows, seed=seed)
    document = {
        "manifest": metadata,
        "paired_family_contrasts": paired,
        "metrics": grouped,
        "predictions": [asdict(r) for r in rows],
    }
    interruptions = output / "interruptions.jsonl"
    if interruptions.exists():
        document["interruptions"] = [
            json.loads(line) for line in interruptions.read_text().splitlines()
        ]
    with (output / "predictions.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(asdict(rows[0])))
        writer.writeheader()
        for row in rows:
            writer.writerow(
                {
                    key: json.dumps(value, ensure_ascii=False)
                    for key, value in asdict(row).items()
                }
            )
    lines = [
        "# ALEA evaluation",
        "",
        f"Split **{metadata['split']}**",
        "",
        "| Mode | Scored | Score agreement | Selective agreement | Coverage | "
        "Linked-tool recall | Backend failures |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for mode, result in grouped.items():
        fields = [
            "in_scope",
            "overall_correctness",
            "selective_accuracy",
            "coverage",
            "linked_tool_proxy_recall",
            "backend_failures",
        ]
        lines.append(
            f"| {mode} | " + " | ".join(str(result[key]) for key in fields) + " |"
        )
    lines += [
        "",
        "Automatic reference scores measure numeric agreement.",
        "See results.json for exclusions and completion across all well-posed trials.",
        "See results.json for clarification, abstention, and diagnostic metrics.",
        "Wilson intervals are descriptive and only reported for one trial per family.",
    ]
    if paired:
        lines.extend(
            [
                "",
                "## Paired family contrasts",
                "",
                "Positive changes favor the treatment. Intervals resample families.",
                "",
                "| Treatment vs reference | Pairs | Families | Mean change |",
                "| --- | ---: | ---: | ---: |",
            ]
        )
        for pair in paired:
            lines.append(
                f"| {pair['treatment']} vs {pair['reference']} | "
                f"{pair['paired_trials']} "
                f"| {pair['families']} | {pair['family_macro_delta']} |"
            )
    (output / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    pending = output / "results.json.tmp"
    pending.write_text(
        json.dumps(document, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    pending.replace(output / "results.json")


def audit(settings: Settings, split: str) -> tuple[str, str, list[Case]]:
    """Check references, family separation and verbatim question overlap."""
    dev_hash, development = load_cases(
        settings.evaluation.dataset_dir / "benchmark-dev.jsonl"
    )
    test_hash, heldout = load_cases(
        settings.evaluation.dataset_dir / "benchmark-test.jsonl"
    )
    check_split(development, heldout)
    fingerprint = _audit_context(settings, [*development, *heldout], heldout)
    if split == "dev":
        return fingerprint, dev_hash, development
    return fingerprint, test_hash, heldout


def _audit_context(
    settings: Settings,
    questions: list[Case] | list[Question],
    heldout: list[Case] | list[Question],
) -> str:
    fingerprint, concepts = load_corpus(settings.rag.course_path)
    known = {concept.source_id for concept in concepts}
    prompt_root = files("alea").joinpath("prompts")
    prompts = [
        item.read_text(encoding="utf-8")
        for item in prompt_root.iterdir()
        if item.name.endswith(".txt")
    ]
    if settings.model.prompt_path:
        prompts.append(Path(settings.model.prompt_path).read_text(encoding="utf-8"))

    def normalize(text: str) -> str:
        return " ".join(re.findall(r"[^\W_]+", text.casefold()))

    material = [normalize(concept.excerpt) for concept in concepts]
    material.extend(normalize(prompt) for prompt in prompts)
    heldout_questions = {normalize(case.question) for case in heldout}
    for filename in (
        "exercises-dev.jsonl",
        "retrieval-dev.jsonl",
        "benchmark-dev.jsonl",
    ):
        if not heldout_questions:
            break
        fixture = settings.evaluation.dataset_dir / filename
        if (
            heldout_questions
            and fixture.is_file()
            and any(
                normalize(json.loads(line)["question"]) in heldout_questions
                for line in fixture.read_text(encoding="utf-8").splitlines()
            )
        ):
            raise ValueError("Held-out question overlaps a development fixture")
    for case in questions:
        if isinstance(case, Case) and set(case.sources) - known:
            raise ValueError(f"Unresolved source annotations in {case.id}")
        if any(normalize(case.question) in document for document in material):
            raise ValueError(
                f"Benchmark question is present in model context: {case.id}"
            )
    return fingerprint


def audit_reference(settings: Settings, split: str) -> tuple[str, ReferenceDataset]:
    """Audit the requested reference split offline, with cross-split checks for test."""
    if split not in {"dev", "test"}:
        raise ValueError("Expected split dev or test")
    directory = settings.evaluation.dataset_dir / "reference-v1"
    paths = [settings.rag.course_path, settings.rag.vocabulary_path]
    if settings.model.prompt_path:
        paths.append(Path(settings.model.prompt_path))
    if any(path.resolve().is_relative_to(directory.resolve()) for path in paths):
        raise ValueError("Reference dataset files cannot serve as inference context")
    development = load_reference(directory, "development")
    if split == "dev":
        return _audit_context(settings, development.questions, []), development
    heldout = load_reference(directory, "held-out")
    check_reference_split(development, heldout)
    knowledge = _audit_context(settings, heldout.questions, heldout.questions)
    return knowledge, heldout


def _reference_selection(
    reference: ReferenceDataset,
    settings: Settings,
    *,
    pilot: bool,
    operational: bool,
    primary: bool,
) -> tuple[list[Question], dict[str, object] | None]:
    if operational:
        return select_operational(reference, settings.evaluation.seed)
    if pilot:
        return select_pilot(reference, settings.evaluation.seed)
    if primary:
        return select_primary(reference)
    return reference.questions, None


def run(
    settings: Settings,
    split: str,
    modes: tuple[Mode, ...],
    output: Path,
    *,
    resume: bool = False,
    dataset: DatasetName = "legacy",
    pilot: bool = False,
    operational: bool = False,
    primary: bool = False,
    question_ids: tuple[str, ...] = (),
    case_file: Path | None = None,
    trial_started: Callable[[str, str, Mode, int, int], None] | None = None,
    trial_finished: Callable[[Prediction], None] | None = None,
    trial_interrupted: Callable[[Prediction], None] | None = None,
    should_stop: Callable[[], bool] | None = None,
) -> None:
    if sum((pilot, operational, primary)) > 1:
        raise ValueError("Choose one reference selection")
    if (pilot or operational) and (dataset, split) != ("reference-v1", "dev"):
        raise ValueError("Pilot selections require --dataset reference-v1 --split dev")
    if primary and dataset != "reference-v1":
        raise ValueError("Primary selection requires --dataset reference-v1")
    if operational and (modes != ("E",) or settings.evaluation.repetitions != 1):
        raise ValueError("The operational pilot requires mode E and one repetition")
    if "D-balanced" in modes and (dataset, split) != ("reference-v1", "dev"):
        raise ValueError("D-balanced is a reference development experiment")
    if settings.model.backend == Backend.MOCK:
        raise ValueError("Select a real provider for a measured benchmark")
    reference = None
    selected: list[Case] | list[Question]
    selection: dict[str, object] | None
    if case_file is not None:
        if dataset != "legacy" or split != "dev" or pilot or operational or primary:
            raise ValueError("A generated case file requires legacy development mode")
        fingerprint, selected = load_cases(case_file)
        knowledge = _audit_context(settings, selected, [])
        selection = {"method": "generated-case-file"}
    elif dataset == "reference-v1":
        knowledge, reference = audit_reference(settings, split)
        fingerprint = reference.fingerprint
        selected, selection = _reference_selection(
            reference, settings, pilot=pilot, operational=operational, primary=primary
        )
    elif dataset == "legacy":
        knowledge, fingerprint, selected = audit(settings, split)
        selection = None
    else:
        raise ValueError("Unknown evaluation dataset")
    if question_ids:
        if reference is None or split != "dev" or pilot or operational or primary:
            raise ValueError("Custom selection is for reference development only")
        questions = {q.id: q for q in reference.questions}
        if (
            len(set(question_ids)) != len(question_ids)
            or not set(question_ids) <= questions.keys()
        ):
            raise ValueError("Invalid selected question IDs")
        selected = [questions[identifier] for identifier in question_ids]
        selection = {
            "method": "explicit-development-v1",
            "question_ids": list(question_ids),
        }
    if settings.model.backend == Backend.OLLAMA:
        digest = ChatProvider(settings).ollama_models().get(settings.model.id)
        if not digest:
            raise ValueError(
                "Ollama model unavailable. Check ollama list and model.id."
            )
        if settings.model.revision and settings.model.revision != digest:
            raise ValueError("Installed Ollama model does not match model.revision")
        settings = replace(settings, model=replace(settings.model, revision=digest))
    metadata = manifest(settings, split, fingerprint, knowledge, modes)
    metadata["dataset"] = reference.provenance if reference else {"name": "legacy"}
    if selection is not None:
        metadata["selection"] = selection
    manifest_path = output / "manifest.json"
    checkpoint_path = output / "predictions.partial.jsonl"
    rows: list[Prediction] = []
    fragment = b""
    checkpoint_bytes = b""
    if resume:
        if (output / "results.json").exists():
            raise ValueError("Evaluation already completed")
        previous = json.loads(manifest_path.read_text(encoding="utf-8"))
        normalized = json.loads(json.dumps(metadata))
        if previous.get("selection") != normalized.get("selection") or any(
            previous.get(key) != value
            for key, value in normalized.items()
            if key != "timestamp_utc"
        ):
            raise ValueError("Run configuration or inputs changed since the checkpoint")
        metadata["timestamp_utc"] = previous["timestamp_utc"]
        if checkpoint_path.exists():
            raw = checkpoint_path.read_bytes()
            marker = raw.rfind(b"\n") + 1
            checkpoint_bytes, fragment = raw[:marker], raw[marker:]
            rows = [
                Prediction(**json.loads(line)) for line in checkpoint_bytes.splitlines()
            ]
    else:
        output.mkdir(parents=True, exist_ok=False)
        manifest_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    providers = {
        mode: ChatProvider(settings, include_notes=mode != "C") for mode in modes
    }
    jobs: list[tuple[Case | Question, Mode, int]] = []
    rng = random.Random(settings.evaluation.seed)
    for repetition in range(settings.evaluation.repetitions):
        cases = selected.copy()
        rng.shuffle(cases)
        for case in cases:
            order = list(modes)
            rng.shuffle(order)
            jobs.extend((case, mode, repetition) for mode in order)
    expected = [
        (case.id, mode, iteration) for case, mode, iteration in jobs[: len(rows)]
    ]
    if [(r.id, r.mode, r.repetition) for r in rows] != expected:
        raise ValueError("Checkpoint rows do not match the planned run")
    if fragment:
        # Preserve the original bytes before retrying the uncommitted trial.
        with (output / "checkpoint-fragments.jsonl").open("a", encoding="utf-8") as log:
            log.write(
                json.dumps(
                    {"offset": len(checkpoint_bytes), "fragment_hex": fragment.hex()}
                )
                + "\n"
            )
        with checkpoint_path.open("r+b") as checkpoint_file:
            checkpoint_file.truncate(len(checkpoint_bytes))
    if trial_finished is not None:
        for previous_row in rows:
            trial_finished(previous_row)
    with checkpoint_path.open("a", encoding="utf-8") as checkpoint:
        for case, mode, repetition in islice(jobs, len(rows), None):
            if should_stop is not None and should_stop():
                return
            if trial_started is not None:
                trial_started(case.id, case.question, mode, len(rows), len(jobs))
            if isinstance(case, Case):
                row = predict(case, mode, repetition, settings, providers[mode])
            else:
                assert reference is not None
                row, _ = _infer(
                    case, mode, repetition, settings, providers[mode], reference=True
                )
                key = reference.keys[case.id]
                row.family, row.chapter = key.family, key.chapter
                row.expected_status = key.status
                row.reference_verification = key.verification_method
                row.reference_behavior = key.behavior
                if mode in ("B", "D", "E", "D-balanced"):
                    targets = set(key.concept_ids)
                    row.missing_concepts = tuple(
                        sorted(targets - set(row.retrieved_sources))
                    )
                    if targets:
                        row.retrieval_recall = 1 - len(row.missing_concepts) / len(
                            targets
                        )
                if mode not in ("A", "B"):
                    linked = linked_tools(key.concept_ids)
                    row.missing_linked_tools = tuple(
                        sorted(linked - set(row.candidate_tools))
                    )
                    if linked:
                        row.tool_proxy_recall = 1 - len(row.missing_linked_tools) / len(
                            linked
                        )
                solution = (
                    Solution.loads(json.dumps(row.solution))
                    if row.solution is not None and key.exclusion is None
                    else None
                )
                row.correct, row.scoring_exclusion = score_reference(
                    row.status, solution.result if solution else row.result, key
                )
            if row.status == "backend_unavailable" and (
                not rows or row.operational_failure in {"authentication", "rate_limit"}
            ):
                with (output / "interruptions.jsonl").open(
                    "a", encoding="utf-8"
                ) as log:
                    log.write(json.dumps(asdict(row), ensure_ascii=False) + "\n")
                if trial_interrupted is not None:
                    trial_interrupted(row)
                raise ValueError(
                    f"Campaign paused at {row.id} ({row.mode}). {row.message}"
                )
            rows.append(row)
            checkpoint.write(json.dumps(asdict(row), ensure_ascii=False) + "\n")
            checkpoint.flush()
            if trial_finished is not None:
                trial_finished(row)
    usage = resource.getrusage(resource.RUSAGE_SELF)
    metadata["client_resource_usage"] = {
        "max_rss": usage.ru_maxrss,
        "rss_unit": "bytes" if sys.platform == "darwin" else "KiB",
        "user_seconds": usage.ru_utime,
        "system_seconds": usage.ru_stime,
        "session": "resume_session_only" if resume else "entire_client_run",
    }
    _write_reports(output, rows, metadata)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path)
    parser.add_argument("--profile")
    parser.add_argument("--split", choices=("dev", "test"), default="dev")
    parser.add_argument(
        "--dataset", choices=("legacy", "reference-v1"), default="legacy"
    )
    parser.add_argument("--mode", choices=AVAILABLE_MODES, action="append")
    subset = parser.add_mutually_exclusive_group()
    subset.add_argument(
        "--pilot", action="store_true", help="Select 24 development roots."
    )
    subset.add_argument(
        "--operational-pilot",
        action="store_true",
        help="Select five development roots in mode E with one repetition.",
    )
    subset.add_argument("--primary", action="store_true", help="Select primary roots.")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument(
        "--audit",
        action="store_true",
        help="Check the corpus and splits offline without running inference.",
    )
    parser.add_argument("--set", action="append", nargs=2, default=[])
    args = parser.parse_args()
    try:
        settings = load_settings(
            args.config, profile=args.profile, overrides=dict(args.set)
        )
        if (args.pilot or args.operational_pilot) and (args.dataset, args.split) != (
            "reference-v1",
            "dev",
        ):
            parser.error("Pilot selections require --dataset reference-v1 --split dev")
        if args.primary and args.dataset != "reference-v1":
            parser.error("--primary requires --dataset reference-v1")
        if args.audit:
            if args.dataset == "reference-v1":
                knowledge, reference = audit_reference(settings, args.split)
                questions, selection = _reference_selection(
                    reference,
                    settings,
                    pilot=args.pilot,
                    operational=args.operational_pilot,
                    primary=args.primary,
                )
                count, fingerprint = len(questions), reference.fingerprint
                provenance = reference.provenance
                exclusions = Counter(
                    key.exclusion
                    for question in questions
                    if (key := reference.keys[question.id]).exclusion is not None
                )
            else:
                selection = None
                knowledge, fingerprint, cases = audit(settings, args.split)
                count, provenance, exclusions = (
                    len(cases),
                    {"name": "legacy"},
                    Counter(),
                )

            print(
                json.dumps(
                    {
                        "split": args.split,
                        "questions": count,
                        "dataset": provenance,
                        "automatic_targets": count - sum(exclusions.values()),
                        "exclusions": exclusions,
                        "dataset_sha256": fingerprint,
                        "knowledge_sha256": knowledge,
                        "inference": False,
                        "selection": selection,
                    }
                )
            )
            return 0
        if args.resume and args.output is None:
            parser.error("--resume requires --output")
        output = args.output or (
            settings.evaluation.output_dir
            / datetime.now(UTC).strftime("%Y%m%dT%H%M%S%f")
        )
        run(
            settings,
            args.split,
            tuple(
                dict.fromkeys(
                    args.mode or (("E",) if args.operational_pilot else MODES)
                )
            ),
            output,
            resume=args.resume,
            dataset=cast(DatasetName, args.dataset),
            pilot=args.pilot,
            operational=args.operational_pilot,
            primary=args.primary,
        )
    except KeyboardInterrupt:
        return 130
    except (OSError, ValueError, KeyError) as error:
        parser.error(str(error))
    print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
