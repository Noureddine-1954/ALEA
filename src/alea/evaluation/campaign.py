"""Prepare bounded browser campaigns for the existing reference evaluator."""

import random
import re
from collections.abc import Mapping
from dataclasses import dataclass, replace
from pathlib import Path
from threading import Event
from typing import cast

from alea.evaluation.pilot import (
    CHAPTERS,
    primary_questions,
    select_operational,
    select_pilot,
    select_primary,
)
from alea.evaluation.reference import load_reference
from alea.evaluation.run import AVAILABLE_MODES, MODES, Mode, Prediction, run
from alea.lab import Job, Reporter
from alea.settings import Backend, Settings

ROOT = Path("runs/laboratory")
PRESETS = ("quick", "development", "retrieval", "full", "held-out", "custom")


@dataclass(frozen=True)
class Campaign:
    settings: Settings
    preset: str
    split: str
    modes: tuple[Mode, ...]
    selection: tuple[str, ...]
    references: dict[str, str]

    def preview(self) -> dict[str, object]:
        model = self.settings.model
        limits = self.settings.agent
        trials = (
            len(self.selection) * len(self.modes) * self.settings.evaluation.repetitions
        )
        calls = min(limits.max_model_calls, 1 + limits.max_retries)
        requests = trials * calls * (1 + model.rate_limit_retries)
        return {
            "preset": self.preset,
            "dataset": "reference-v1",
            "split": self.split,
            "profile": self.settings.profile,
            "model": model.id,
            "questions": len(self.selection),
            "modes": self.modes,
            "trials": trials,
            "request_ceiling": requests,
            "output_token_ceiling": requests * model.max_output_tokens,
            "seed": self.settings.evaluation.seed,
            "repetitions": self.settings.evaluation.repetitions,
            "rate_limit_retries": model.rate_limit_retries,
            "remote": model.backend == Backend.OPENAI_COMPATIBLE,
            "quota": "Account quota is not provided by ALEA. Check with your provider.",
            "cost": "Billable profiles are disabled in this laboratory.",
        }

    def job(self, identifier: str, *, resume: bool) -> Job:
        if not re.fullmatch(r"[a-f0-9]{32}", identifier):
            raise ValueError("Invalid campaign identifier.")
        output = ROOT / identifier

        def execute(stop: Event, emit: Reporter) -> int:
            done = 0
            emit({"kind": "progress", **self.preview(), "campaign": identifier})
            if resume and (not output.is_dir() or output.is_symlink()):
                raise ValueError("Campaign checkpoint unavailable.")

            def started(
                question_id: str, question: str, mode: Mode, count: int, total: int
            ) -> None:
                emit(
                    {
                        "kind": "progress",
                        "question_id": question_id,
                        "question": question,
                        "mode": mode,
                        "completed": count,
                        "remaining": total - count,
                    }
                )

            def finished(row: Prediction) -> None:
                nonlocal done
                done += 1
                emit(
                    {
                        "kind": "trial",
                        "id": row.id,
                        "mode": row.mode,
                        "chapter": row.chapter,
                        "status": row.status,
                        "operational_failure": row.operational_failure,
                        "numerical_agreement": row.correct,
                        "exclusion": row.scoring_exclusion,
                        "coverage": row.status == "solved",
                        "review": "pending",
                        "reference": self.references[row.id],
                        "latency_seconds": row.inference_seconds
                        if row.transport_attempts
                        else None,
                        "requests": row.transport_attempts,
                        "provider_calls_ok": row.provider_calls_ok,
                        "provider_calls_failed": row.provider_calls_failed,
                        "prompt_tokens": row.prompt_tokens,
                        "completion_tokens": row.completion_tokens,
                        "retrieval_recall": row.retrieval_recall,
                        "linked_tool_recall": row.tool_proxy_recall,
                        "execution_success": row.execution_success,
                        "tool_calls": row.tool_calls,
                        "failed_tool_calls": row.failed_tool_calls,
                        "corrected": row.attempts > 1,
                    }
                )
                emit({"kind": "progress", "completed": done})

            def interrupted(row: Prediction) -> None:
                emit(
                    {
                        "kind": "progress",
                        "interruption": row.operational_failure,
                        "provider_diagnostic": row.provider_diagnostic,
                    }
                )

            run(
                self.settings,
                self.split,
                self.modes,
                output,
                resume=resume,
                dataset="reference-v1",
                pilot=self.preset in {"development", "retrieval"},
                primary=self.preset in {"full", "held-out"},
                question_ids=self.selection
                if self.preset in {"quick", "custom"}
                else (),
                trial_started=started,
                trial_finished=finished,
                trial_interrupted=interrupted,
                should_stop=stop.is_set,
            )
            return 130 if stop.is_set() else 0

        return execute


def prepare(
    request: Mapping[str, object], available: Mapping[str, Settings]
) -> Campaign:
    preset, profile = request.get("preset"), request.get("profile")
    if (
        preset not in PRESETS
        or not isinstance(profile, str)
        or profile not in available
    ):
        raise ValueError("Choose a listed preset and launcher-authorized profile.")
    settings = available[profile]
    if (
        settings.model.backend == Backend.MOCK
        or settings.model.billable
        or (
            settings.model.backend == Backend.OPENAI_COMPATIBLE
            and not settings.remote.allow_network
        )
    ):
        raise ValueError(
            "Choose an enabled real provider with a nonbillable configuration."
        )
    seed = request.get("seed", settings.evaluation.seed)
    repeats = request.get("repetitions", 1)
    output = request.get("output_tokens", settings.model.max_output_tokens)
    budget = request.get("requests", 10000)
    if (
        type(seed) is not int
        or not 0 <= seed < 2**32
        or type(repeats) is not int
        or not 1 <= repeats <= 5
    ):
        raise ValueError("Choose a nonnegative seed and one to five repetitions.")
    if type(output) is not int or not 1 <= output <= settings.model.max_output_tokens:
        raise ValueError("Output tokens must fit the selected profile budget.")
    if type(budget) is not int or not 1 <= budget <= 10000:
        raise ValueError("Choose a request ceiling between 1 and 10000.")
    if preset == "held-out" and (
        seed != settings.evaluation.seed
        or output != settings.model.max_output_tokens
        or repeats != settings.evaluation.repetitions
    ):
        raise ValueError(
            "Use the launcher configuration unchanged for held-out evaluation."
        )
    settings = replace(
        settings,
        evaluation=replace(settings.evaluation, seed=seed, repetitions=repeats),
        model=replace(settings.model, max_output_tokens=output),
    )
    split = "test" if preset == "held-out" else "dev"
    data = load_reference(
        settings.evaluation.dataset_dir / "reference-v1",
        "held-out" if split == "test" else "development",
    )
    modes = MODES
    if preset == "quick":
        choices, _ = select_operational(data, seed)
        modes = ("A", "E")
    elif preset in {"development", "retrieval"}:
        choices, _ = select_pilot(data, seed)
        if preset == "retrieval":
            modes = ("D", "D-balanced")
    elif preset == "custom":
        count = request.get("count", 12)
        chapter = request.get("chapter", "")
        difficulty = request.get("difficulty", "")
        category = request.get("category", "")
        asked_modes = request.get("modes", list(MODES))
        if (
            type(count) is not int
            or not 1 <= count <= 122
            or chapter not in ("", *CHAPTERS)
            or not isinstance(difficulty, str)
            or not isinstance(category, str)
            or not isinstance(asked_modes, list)
            or not asked_modes
            or any(item not in AVAILABLE_MODES for item in asked_modes)
        ):
            raise ValueError("Invalid custom experiment scope.")
        modes = tuple(dict.fromkeys(cast(list[Mode], asked_modes)))
        choices = [
            q
            for q in primary_questions(data)
            if (not chapter or data.keys[q.id].chapter == chapter)
            and (not difficulty or data.keys[q.id].difficulty == difficulty)
            and (not category or data.keys[q.id].category == category)
        ]
        random.Random(seed).shuffle(choices)
        choices = choices[:count]
        if not choices:
            raise ValueError("No questions match the requested scope.")
    else:
        choices, _ = select_primary(data)
    selection = tuple(q.id for q in choices)
    campaign = Campaign(
        settings,
        str(preset),
        split,
        modes,
        selection,
        {q.id: data.keys[q.id].answer for q in choices},
    )
    if cast(int, campaign.preview()["request_ceiling"]) > budget:
        raise ValueError("The planned campaign exceeds the selected request ceiling.")
    return campaign
