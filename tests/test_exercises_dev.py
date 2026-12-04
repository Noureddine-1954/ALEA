"""Run the authored development plans through retrieval, execution and rendering."""

import json
from pathlib import Path

import pytest

from alea.agent import solve
from alea.agent.provider import MockProvider
from alea.agent.render import render
from alea.config import load_settings

ROOT = Path(__file__).resolve().parents[1]
SETTINGS = load_settings(ROOT / "config/default.toml", environ={})
CASES = [
    json.loads(line)
    for line in (ROOT / "data/evaluation/exercises-dev.jsonl")
    .read_text(encoding="utf-8")
    .splitlines()
]


@pytest.mark.parametrize("case", CASES, ids=[case["id"] for case in CASES])
def test_development_exercise(case: dict[str, object]) -> None:
    question = case["question"]
    assert isinstance(question, str) and case["oracle"]
    raw = json.dumps(case["plan"])
    answer = solve(question, SETTINGS, MockProvider((raw,)))
    assert answer.status == case["expected_status"], answer.message
    packet = json.loads(render(answer, structured=True))
    expected = case["expected"]
    if isinstance(expected, float):
        assert packet["result"] == pytest.approx(expected, rel=1e-12)
        assert packet["result_precision"] == "approximate"
    else:
        assert packet["result"] == expected
    assert packet["scripted"]
    assert packet["verification"]["interpretation"] == "unverified"
    if answer.status == "solved":
        assert all(row.verified for row in answer.trace)
        assert all(c["verification"] == "provisional" for c in packet["citations"])
    else:
        assert not answer.trace
    if case["id"] == "en-net-exact":
        assert packet["unit"] == "dollars" and packet["target"] == "Net gain"


def test_new_schema_constrains_flags_and_grounding() -> None:
    from alea.agent.schema import plan_schema
    from alea.retrieval import retrieve

    case = next(row for row in CASES if row["id"] == "en-discrete-interval")
    context = retrieve(case["question"], SETTINGS.rag)
    grammar = json.dumps(plan_schema(context))
    assert '"discrete_interval"' in grammar
    assert '"type": "boolean"' in grammar
    assert '"target"' in grammar and '"unit"' in grammar


def test_flags_cannot_be_replaced_with_counts() -> None:
    from copy import deepcopy

    case = deepcopy(next(row for row in CASES if row["id"] == "en-discrete-interval"))
    case["plan"]["steps"][0]["args"]["include_lower"] = 0
    answer = solve(
        case["question"], SETTINGS, MockProvider((json.dumps(case["plan"]),))
    )
    assert answer.status == "validation_failed"
    assert not answer.trace
