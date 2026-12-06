import json
import re
from fractions import Fraction
from pathlib import Path
from typing import Any

import pytest

from alea.agent.http_provider import ChatProvider
from alea.config import load_settings
from alea.evaluation.moulinette import (
    ARMS,
    _all_families,
    _composite_case,
    _tool_case,
    coverage,
    figures,
    generate,
    main,
    tool_families,
    workload,
)
from alea.evaluation.moulinette_reference import calculate, calculate_composite
from alea.evaluation.run import run
from alea.registry import TOOL_REGISTRY


def _restore(value: Any) -> Any:
    if isinstance(value, list):
        return tuple(_restore(item) for item in value)
    if isinstance(value, str) and re.fullmatch(r"-?\d+/[1-9]\d*", value):
        return Fraction(value)
    if isinstance(value, str) and re.fullmatch(r"-?\d+", value):
        return int(value)
    return value


def _verify_case(row: dict[str, object]) -> None:
    family = str(row["family"]).removeprefix("moulinette-")
    name = str(row["oracle_id"])
    raw_args = row["oracle_arguments"]
    assert isinstance(raw_args, dict)
    args = {key: _restore(value) for key, value in raw_args.items()}
    if family.startswith("tool-"):
        reference = calculate(name, args)
        result = TOOL_REGISTRY[name].call(args)
    else:
        reference = calculate_composite(name, args)
        result = reference
    expected = row["expected"]
    if type(reference) is bool:
        assert expected is reference
        assert result is reference
    elif row["approximate"]:
        assert isinstance(expected, (str, int, float))
        assert isinstance(result, (int, float, Fraction))
        assert abs(float(expected) - float(reference)) <= max(
            1e-9, abs(float(reference)) * 1e-8
        )
        assert abs(float(result) - float(reference)) <= max(
            1e-9, abs(float(reference)) * 1e-8
        )
    else:
        assert isinstance(expected, (str, int, Fraction))
        assert isinstance(result, (int, Fraction))
        assert Fraction(str(expected)) == Fraction(reference)
        assert Fraction(result) == Fraction(reference)


def test_catalog_covers_75_distinct_scalar_probability_operations() -> None:
    tools = tool_families()
    assert len(tools) == 75
    assert len({family["id"] for family in tools}) == 75
    assert {family["chapter"] for family in tools} == {
        "COMB",
        "PROB",
        "DISCRETE",
        "CONTINUOUS",
    }
    assert {family["name"] for family in tools} >= {
        "combination",
        "union_probability",
        "conditional_probability",
        "is_independent",
        "bayes",
        "tree_path_probability",
        "expectation",
        "variance",
        "affine_distribution",
        "bernoulli_pmf",
        "binomial_pmf",
        "geometric_pmf",
        "hypergeometric_pmf",
        "poisson_pmf",
        "uniform_pdf",
        "exponential_pdf",
        "normal_pdf",
    } - {"affine_distribution"}


def test_every_generator_family_has_independent_reference_checks() -> None:
    families = _all_families()
    assert len(families) == 91
    assert sum(bool(family["multi_step"]) for family in families) == 16
    for family in families:
        row = (
            _tool_case(family, 0)
            if str(family["id"]).startswith("tool-")
            else _composite_case(family, 0)
        )
        _verify_case(row)
        for offset in range(1, 65):
            variant = (
                _tool_case(family, offset)
                if str(family["id"]).startswith("tool-")
                else _composite_case(family, offset)
            )
            _verify_case(variant)


@pytest.mark.parametrize("count", [8, 100, 500, 1000, 5000])
def test_staged_corpora_are_balanced_unique_and_independently_checked(
    count: int,
) -> None:
    assert count % 4 == 0
    rows = generate(2026, count // 4)
    stats = coverage(rows)
    assert len(rows) == count
    assert len({row["id"] for row in rows}) == count
    assert len({row["question"] for row in rows}) == count
    assert isinstance(stats["chapters"], dict)
    assert stats["chapters"] == {
        "COMB": count // 4,
        "CONTINUOUS": count // 4,
        "DISCRETE": count // 4,
        "PROB": count // 4,
    }
    assert isinstance(stats["family_count"], int)
    assert isinstance(stats["concept_count"], int)
    assert isinstance(stats["multi_step_count"], int)
    assert stats["family_count"] >= min(count, 80)
    assert stats["concept_count"] >= min(count, 9)
    assert stats["multi_step_count"] > 0
    assert rows == generate(2026, count // 4)
    for row in rows:
        _verify_case(row)


@pytest.mark.parametrize(
    ("count", "output_tokens", "prompt_bytes", "context_tokens"),
    [
        (8, 65536, 2048000, 4194304),
        (100, 819200, 25600000, 52428800),
        (500, 4096000, 128000000, 262144000),
        (1000, 8192000, 256000000, 524288000),
        (5000, 40960000, 1280000000, 2621440000),
    ],
)
def test_staged_workload_ceilings(
    count: int, output_tokens: int, prompt_bytes: int, context_tokens: int
) -> None:
    settings = load_settings(profile="groq", environ={})
    estimate = workload(settings, count)
    assert estimate["trials"] == count * 4
    assert estimate["maximum_requests"] == count * 4
    assert estimate["requested_output_token_ceiling"] == output_tokens
    assert estimate["request_bytes_ceiling"] == prompt_bytes
    assert estimate["model_context_token_ceiling"] == context_tokens


def test_moulinette_isolation_resume_and_export(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    family = next(row for row in tool_families() if row["name"] == "combination")
    item = _tool_case(family, 0)
    item.update(id="ML-COMB-INTEGRATION-001", language="en", status="solved")
    cases = tmp_path / "cases.jsonl"
    cases.write_text(json.dumps(item) + "\n")
    keys = {item["question"]: str(item["expected"])}
    settings = load_settings(profile="groq", environ={})
    assert workload(settings, 1)["maximum_requests"] == 4
    observations: list[tuple[bool, bool]] = []

    def complete(
        self: ChatProvider, system: str, user: str, *args: Any, **kw: Any
    ) -> str:
        payload = json.loads(user)
        assert set(payload) <= {
            "question",
            "language",
            "answer_policy",
            "max_steps",
            "tools",
            "notes",
        }
        tools = bool(payload.get("tools"))
        notes = bool(payload.get("notes"))
        observations.append((notes, tools))
        if tools:
            if not notes:
                assert all(not tool["sources"] for tool in payload["tools"])
            return json.dumps(
                {
                    "status": "ready",
                    "assumptions": [],
                    "steps": [
                        {"id": "count", "tool": "combination", "args": {"n": 4, "k": 2}}
                    ],
                    "answer_ref": "count",
                }
            )
        return json.dumps(
            {
                "status": "solved",
                "result": keys[payload["question"]],
                "message": "Synthetic baseline response.",
            }
        )

    monkeypatch.setattr(ChatProvider, "complete", complete)
    output = tmp_path / "run"
    run(
        settings,
        "dev",
        ARMS,
        output,
        case_file=cases,
        should_stop=lambda: len(observations) == 2,
    )
    checkpoint = output / "predictions.partial.jsonl"
    initial = checkpoint.read_bytes()
    assert len(initial.splitlines()) == 2
    assert not (output / "results.json").exists()
    run(settings, "dev", ARMS, output, case_file=cases, resume=True)
    assert checkpoint.read_bytes().startswith(initial)
    assert len(observations) == 4
    report = json.loads((output / "results.json").read_text())
    expected = {
        "A": (False, False),
        "B": (True, False),
        "C": (False, True),
        "D": (True, True),
    }
    for row, resources in zip(report["predictions"], observations, strict=True):
        assert resources == expected[row["mode"]]
        assert row["tool_calls"] == int(row["mode"] in {"C", "D"})
    pytest.importorskip("matplotlib")
    figures(output, "synthetic integration, n=1 per arm")
    assert len(list(output.glob("*.svg"))) == 2


def test_moulinette_zero_budget_stops_and_resumes_without_dispatch(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from unittest.mock import Mock

    output = tmp_path / "campaign"
    transport = Mock(side_effect=AssertionError("No request fits the budget"))
    monkeypatch.setattr(ChatProvider, "_request", transport)
    args = [
        "moulinette",
        str(tmp_path / "cases.jsonl"),
        "--per-chapter",
        "2",
        "--output",
        str(output),
        "--authorize-inference",
        "--request-budget",
        "0",
    ]
    for extra in ([], ["--resume"]):
        monkeypatch.setattr("sys.argv", args + extra)
        with pytest.raises(SystemExit) as raised:
            main()
        assert raised.value.code == 2
        assert "budget exhausted" in capsys.readouterr().err
        assert (output / "manifest.json").is_file()
        assert not (output / "predictions.partial.jsonl").read_bytes()
    transport.assert_not_called()
