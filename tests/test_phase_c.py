"""Phase C checks remain independent of model downloads and remote services."""

import json
import os
from dataclasses import replace
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from alea.agent.http_provider import InferenceCall
from alea.agent.provider import Request
from alea.config import load_settings
from alea.diagnostics import diagnose
from alea.evaluation.dataset import Case, check_split, load_cases
from alea.evaluation.run import audit, metrics, predict
from alea.evaluation.scoring import compare
from alea.retrieval import retrieve
from alea.retrieval.corpus import load_corpus
from alea.settings import Language, Settings
from alea.terminal import banner

ROOT = Path(__file__).resolve().parents[1]
MOCK = load_settings(ROOT / "config/default.toml", environ={})
LOCAL = load_settings(ROOT / "config/default.toml", profile="local", environ={})
UNIFORM_PLAN = json.dumps(
    {
        "status": "ready",
        "assumptions": [],
        "steps": [
            {
                "id": "p",
                "tool": "uniform_probability",
                "source": "PROB-UNIFORM-001",
                "args": {"favorable": 2, "total": 6},
            }
        ],
        "answer_ref": "p",
    }
)


def test_recursive_corpus_priority_and_fingerprint(tmp_path: Path) -> None:
    def write(path: Path, key: str, provenance: str) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            f"## PROB-{key}-001 — Quasar\n- Source: Lesson\n{provenance}"
            "- Applicability: Context.\n- Formula: X\n\nDefinition of a quasar.\n",
            encoding="utf-8",
        )

    course = tmp_path / "course/chapter-1/quasar.md"
    draft = tmp_path / "supplementary/draft.md"
    write(
        course,
        "VERIFIED",
        "- Verification: verified\n- Document: cours.pdf\n- Page: 7\n",
    )
    write(draft, "DRAFT", "- Verification: provisional\n")
    (tmp_path / "sources").mkdir()
    (tmp_path / "sources/original.md").write_text("ignored", encoding="utf-8")
    (tmp_path / "course/original.pdf").write_bytes(b"%PDF")
    rag = replace(MOCK.rag, course_path=tmp_path)
    first = retrieve("quasar", rag)
    assert first.hits[0].concept.source_id == "PROB-VERIFIED-001"
    assert first.hits[0].concept.page == "7"
    assert len(first.hits) == 2
    same, _ = load_corpus(tmp_path)
    assert same == first.corpus_fingerprint
    with course.open("a", encoding="utf-8") as stream:
        stream.write("\nNew example.")
    assert load_corpus(tmp_path)[0] != same
    with pytest.raises(ValueError, match="Markdown"):
        load_corpus(tmp_path / "course/original.pdf")


def test_diagnostic_uses_live_transport_and_records_usage(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def response(value: object) -> MagicMock:
        item = MagicMock()
        item.status = 200
        item.__enter__.return_value = item
        item.read1.side_effect = [json.dumps(value).encode(), b""]
        return item

    factory = MagicMock()
    factory.return_value.getresponse.side_effect = [
        response({"data": [{"id": LOCAL.model.id}]}),
        response(
            {
                "choices": [
                    {
                        "finish_reason": "stop",
                        "message": {
                            "content": json.dumps({"plan": json.loads(UNIFORM_PLAN)})
                        },
                    }
                ],
                "model": LOCAL.model.id,
                "usage": {"prompt_tokens": 12, "completion_tokens": 22},
            }
        ),
    ]
    monkeypatch.setattr("alea.agent.http_provider.http.client.HTTPConnection", factory)
    report = diagnose(LOCAL)
    assert report["status"] == "solved" and report["fixture_matches"]
    assert report["model_listing"] == "listed" and report["schema"] == "valid_response"
    calls = report["calls"]
    assert isinstance(calls, list) and calls[0]["prompt_tokens"] == 12
    assert [c.args for c in factory.return_value.request.call_args_list] == [
        ("GET", "/v1/models"),
        ("POST", "/v1/chat/completions"),
    ]


class SimulatedInference:
    name = "local_llama"

    def __init__(self) -> None:
        self.calls: list[InferenceCall] = []
        self.input: dict[str, object] = {}

    def generate(self, request: Request) -> str:
        self.calls.append(InferenceCall(0.1, 90, 23, "test-model"))
        return "malformed" if request.attempt == 1 else UNIFORM_PLAN

    def complete(
        self,
        instructions: str,
        user_content: str,
        schema: dict[str, object],
        remaining_seconds: float | None = None,
    ) -> str:
        self.input = json.loads(user_content)
        self.calls.append(InferenceCall(0.1, 90, 23, "test-model"))
        return '{"status":"solved","result":"1/3","message":""}'


def test_paired_modes_and_scoring() -> None:
    case = Case(
        "sample",
        "fixture",
        "PROB",
        Language.FR,
        "Par équiprobabilité, quelle est la probabilité de faire 5 ou 6 sur un dé ?",
        "solved",
        "1/3",
        False,
        ("PROB-UNIFORM-001",),
        "uniform_probability",
        {"favorable": 2, "total": 6},
        (),
    )
    provider = SimulatedInference()
    a = predict(case, "A", 0, LOCAL, provider)
    assert a.correct and "notes" not in provider.input
    b = predict(case, "B", 0, LOCAL, provider)
    assert b.correct and b.retrieval_recall == 1 and "notes" in provider.input
    assert set(provider.input) == {"question", "language", "notes"}
    d = predict(case, "D", 0, LOCAL, provider)
    e = predict(case, "E", 0, LOCAL, provider)
    assert d.attempts == 1 and not d.correct
    assert e.correct and e.attempts == 2 and e.parameters_correct
    assert e.prompt_tokens == 180 and e.served_models == ("test-model",)
    summary = metrics([e])
    assert summary["coverage"] == 1 and summary["overall_correctness"] == 1
    assert summary["wilson95_correctness"] is not None
    assert not compare("0.333333", "1/3", False, MOCK.math)
    assert compare("0.333333333333", "1/3", True, MOCK.math)
    assert not compare("true", True, False, MOCK.math)


def test_split_audit_and_plain_brand(monkeypatch: pytest.MonkeyPatch) -> None:
    dev = audit(MOCK, "dev")[2]
    test = audit(MOCK, "test")[2]
    assert dev and test
    _, repeat = load_cases(ROOT / "data/evaluation/benchmark-dev.jsonl")
    with pytest.raises(ValueError, match="overlap"):
        check_split(dev, repeat)
    monkeypatch.setenv("NO_COLOR", "1")
    assert "ALEA" in banner(MOCK) and "\033" not in banner(MOCK)
    assert os.environ["NO_COLOR"] == "1"


def test_kaggle_stage_packages_only_opted_in_assets(tmp_path: Path) -> None:
    import subprocess
    import sys
    from zipfile import ZipFile

    target = tmp_path / "run"
    server = tmp_path / "llama-server"
    model = tmp_path / "model.gguf"
    server.write_bytes(b"test server")
    model.write_bytes(b"test model")
    result = subprocess.run(
        [
            sys.executable,
            "scripts/kaggle_batch.py",
            "prepare",
            str(target),
            "--kernel",
            "owner/run1",
            "--dataset",
            "owner/run1-input",
            "--assets",
            "owner/approved-runtime",
            "--license",
            "CC0-1.0",
            "--server",
            str(server),
            "--gguf",
            str(model),
            "--model",
            "test",
        ],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    assert "kaggle datasets create" in result.stdout
    metadata = json.loads((target / "kernel/kernel-metadata.json").read_text())
    assert metadata["is_private"] is True and metadata["enable_internet"] is False
    assert metadata["dataset_sources"] == ["owner/run1-input", "owner/approved-runtime"]
    with ZipFile(target / "dataset/alea-batch.zip") as bundle:
        names = bundle.namelist()
    assert "src/alea/evaluation/run.py" in names
    assert "knowledge/supplementary/cours.md" in names
    assert all("sources/" not in name and ".env" not in name for name in names)
    assert all(not name.endswith(".gguf") for name in names)


def test_run_reports_with_simulated_provider(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from alea.evaluation.run import run

    monkeypatch.setattr(
        "alea.evaluation.run.ChatProvider", lambda *args, **kwargs: SimulatedInference()
    )
    output = tmp_path / "dev"
    run(LOCAL, "dev", ("A", "E"), output)
    packet = json.loads((output / "results.json").read_text())
    assert packet["metrics"]["A"]["questions"] == 9
    assert packet["metrics"]["E"]["questions"] == 9
    assert (output / "report.md").exists() and (output / "predictions.csv").exists()
    with pytest.raises(ValueError, match="already completed"):
        run(LOCAL, "dev", ("A", "E"), output, resume=True)


def test_interrupted_evaluation_can_resume(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from alea.evaluation import run as runner

    output = tmp_path / "resume"
    monkeypatch.setattr(
        runner, "ChatProvider", lambda *args, **kwargs: SimulatedInference()
    )
    predict_case = runner.predict
    observed: list[str] = []

    def interrupt(
        case: Case,
        mode: runner.Mode,
        repetition: int,
        settings: Settings,
        provider: runner.Inference,
    ) -> runner.Prediction:
        if observed:
            raise KeyboardInterrupt
        observed.append(case.id)
        return predict_case(case, mode, repetition, settings, provider)

    monkeypatch.setattr(runner, "predict", interrupt)
    with pytest.raises(KeyboardInterrupt):
        runner.run(LOCAL, "dev", ("A",), output)
    checkpoint = output / "predictions.partial.jsonl"
    assert len(checkpoint.read_text().splitlines()) == 1
    monkeypatch.setattr(runner, "predict", predict_case)
    runner.run(LOCAL, "dev", ("A",), output, resume=True)
    rows = [json.loads(line) for line in checkpoint.read_text().splitlines()]
    assert len({row["id"] for row in rows}) == 9
    assert rows[0]["id"] == observed[0]
