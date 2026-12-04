"""Offline checks for run-scoped independent knowledge and tool resources."""

import json
from dataclasses import replace
from fractions import Fraction
from pathlib import Path
from types import ModuleType

import pytest

from alea.agent import solve
from alea.agent.provider import MockProvider
from alea.agent.render import render
from alea.config import load_settings
from alea.mathematics.tooling import authorized_tool
from alea.registry import (
    TOOL_REGISTRY,
    ToolRegistry,
    discover_authorized_tools,
)
from alea.retrieval import retrieve

ROOT = Path(__file__).resolve().parents[1]
SETTINGS = load_settings(ROOT / "config/default.toml", environ={})
QUESTION = "Compute a probability for a fair six-sided die."
NOTE = """## TEST-THEORY-001 — Finite probability
- Source: project authored test concept
- Verification: provisional
- Applicability: finite probability
- Formula: P(A)=|A|/|Ω|

A finite probability is a measure of an event.
"""


def encoded(value: object) -> str:
    return json.dumps(value)


def test_all_four_resource_combinations_use_one_solver(tmp_path: Path) -> None:
    knowledge = tmp_path / "knowledge"
    knowledge.mkdir()
    (knowledge / "theory.md").write_text(NOTE, encoding="utf-8")
    settings = replace(SETTINGS, rag=replace(SETTINGS.rag, course_path=knowledge))
    empty = ToolRegistry({})
    theoretical = encoded(
        {
            "status": "direct_answer",
            "message": "An event is a subset of the sample space.",
            "sources": ["TEST-THEORY-001"],
        }
    )
    numerical = encoded(
        {
            "status": "ready",
            "assumptions": [],
            "answer_ref": "p",
            "steps": [
                {
                    "id": "p",
                    "tool": "uniform_probability",
                    "args": {"favorable": 2, "total": 6},
                }
            ],
        }
    )

    # A: model only, experimental direct response, no knowledge or tools.
    a = solve(
        QUESTION,
        settings,
        MockProvider(
            (
                encoded(
                    {
                        "status": "direct_answer",
                        "message": "The probability is 0.3.",
                        "sources": [],
                    }
                ),
            )
        ),
        registry=empty,
        include_knowledge=False,
        policy="experimental",
    )
    assert a.status == "solved" and a.direct and a.result is None
    packet = json.loads(render(a, structured=True))
    assert packet["verification"]["calculation"] == "unverified"
    assert "aucun calcul déterministe" in render(a, structured=False)

    # B: knowledge without tools; an evidence-backed theoretical response is permitted.
    b = solve(QUESTION, settings, MockProvider((theoretical,)), registry=empty)
    assert b.status == "solved" and b.direct
    assert b.direct_sources[0].source_id == "TEST-THEORY-001"

    # C: tools without RAG; source citations are absent while exact math works.
    c = solve(QUESTION, settings, MockProvider((numerical,)), include_knowledge=False)
    assert c.status == "solved" and c.result == Fraction(1, 3)
    assert c.trace[0].source is None and c.trace[0].verified

    # D: both resources; the same execution can cite a real retrieved source.
    d_plan = json.loads(numerical)
    d_plan["steps"][0]["source"] = "PROB-UNIFORM-001"
    d = solve(QUESTION, SETTINGS, MockProvider((encoded(d_plan),)))
    assert d.status == "solved" and d.result == Fraction(1, 3)
    assert d.trace[0].source is not None
    for run, rag, tools in (
        (a, False, False),
        (b, True, False),
        (c, False, True),
        (d, True, True),
    ):
        solution = run.solution()
        assert solution.resources.knowledge_enabled == rag
        assert bool(solution.resources.authorized_tools) == tools
        assert bool(solution.steps) == tools
        assert solution == type(solution).loads(solution.dumps())
    assert b.solution().origin == "model_with_sources"
    assert c.solution().verification == "calculation_checked"
    assert a.solution().origin == "model"
    assert not c.solution().citations


def test_empty_and_missing_knowledge_are_valid(tmp_path: Path) -> None:
    missing_directory = replace(SETTINGS.rag, course_path=tmp_path / "not-created-yet")
    result = retrieve("variance", missing_directory, registry={})
    assert result.hits == () and result.tools == ()
    empty_directory = tmp_path / "empty"
    empty_directory.mkdir()
    assert (
        retrieve(
            "variance", replace(missing_directory, course_path=empty_directory)
        ).hits
        == ()
    )
    broken_note = tmp_path / "broken.md"
    broken_note.write_text("not a concept heading", encoding="utf-8")
    no_rag = replace(missing_directory, course_path=broken_note)
    assert retrieve("variance", no_rag, include_knowledge=False).hits == ()


def test_tool_retrieval_works_without_source_mappings(tmp_path: Path) -> None:
    result = retrieve(
        "probability for a fair die",
        replace(SETTINGS.rag, course_path=tmp_path),
        include_knowledge=False,
    )
    assert result.hits == ()
    assert "uniform_probability" in {candidate.id for candidate in result.tools}
    assert all(not candidate.source_ids for candidate in result.tools)
    too_small = replace(SETTINGS.rag, course_path=tmp_path, context_token_budget=1)
    limited = retrieve("probability for a fair die", too_small, include_knowledge=False)
    assert limited.status == "context_limit" and not limited.tools


def test_tool_discovery_addition_and_removal_from_trusted_module() -> None:
    module = ModuleType("trusted_fixture_math")

    @authorized_tool(
        description="Square an integer.",
        formula="n²",
        applicability="Integer n.",
        bounds=("max_count_input",),
        source="TEST-SQUARE-001",
        example_result=16,
        value=4,
    )
    def square(value: int, *, limits: object = None) -> int:
        """Return the square of an integer."""
        del limits
        return value * value

    square.__module__ = module.__name__
    module.__dict__["square"] = square
    discovered = discover_authorized_tools((module,))
    assert tuple(discovered) == ("square",)
    assert discovered["square"].call({"value": 4}) == 16
    module.__dict__.pop("square")
    assert len(discover_authorized_tools((module,))) == 0


def test_knowledge_addition_and_removal_changes_index_and_fingerprint(
    tmp_path: Path,
) -> None:
    rag = replace(SETTINGS.rag, course_path=tmp_path)
    before = retrieve("finite probability", rag, registry={})
    (tmp_path / "one.md").write_text(NOTE, encoding="utf-8")
    added = retrieve("finite probability", rag, registry={})
    assert [hit.concept.source_id for hit in added.hits] == ["TEST-THEORY-001"]
    assert added.corpus_fingerprint != before.corpus_fingerprint
    (tmp_path / "one.md").unlink()
    removed = retrieve("finite probability", rag, registry={})
    assert not removed.hits and removed.corpus_fingerprint == before.corpus_fingerprint


@pytest.mark.parametrize("status", ["needs_clarification", "unsupported"])
@pytest.mark.parametrize(
    "tools, knowledge", [(False, False), (False, True), (True, False), (True, True)]
)
def test_clarification_and_abstention_in_every_resource_mode(
    tmp_path: Path, status: str, tools: bool, knowledge: bool
) -> None:
    corpus = tmp_path / "notes"
    corpus.mkdir(exist_ok=True)
    (corpus / "note.md").write_text(NOTE, encoding="utf-8")
    settings = replace(SETTINGS, rag=replace(SETTINGS.rag, course_path=corpus))
    raw = encoded({"status": status, "message": "Need more information."})
    answer = solve(
        "Question",
        settings,
        MockProvider((raw,)),
        registry=TOOL_REGISTRY if tools else {},
        include_knowledge=knowledge,
    )
    assert answer.status == status


def test_verified_policy_rejects_uncomputed_numbers_but_experimental_allows_them() -> (
    None
):
    raw = encoded(
        {"status": "direct_answer", "message": "Probability = 0.3", "sources": []}
    )
    verified = solve(QUESTION, SETTINGS, MockProvider((raw,)), registry={})
    experimental = solve(
        QUESTION,
        SETTINGS,
        MockProvider((raw,)),
        registry={},
        include_knowledge=False,
        policy="experimental",
    )
    assert verified.status == "unsupported" and not verified.direct
    assert experimental.status == "solved" and experimental.direct
    assert experimental.result is None


def test_unavailable_tools_and_unretrieved_sources_are_rejected() -> None:
    raw = encoded(
        {
            "status": "ready",
            "assumptions": [],
            "answer_ref": "p",
            "steps": [
                {
                    "id": "p",
                    "tool": "uniform_probability",
                    "source": "PROB-UNIFORM-001",
                    "args": {"favorable": 2, "total": 6},
                }
            ],
        }
    )
    disabled = solve(QUESTION, SETTINGS, MockProvider((raw,)), registry={})
    assert disabled.status == "validation_failed"
    source_free = solve(
        QUESTION, SETTINGS, MockProvider((raw,)), include_knowledge=False
    )
    assert source_free.status == "validation_failed"


def test_multi_step_fraction_references_are_exact_without_knowledge() -> None:
    raw = encoded(
        {
            "status": "ready",
            "assumptions": [],
            "answer_ref": "total",
            "steps": [
                {
                    "id": "p",
                    "tool": "uniform_probability",
                    "args": {"favorable": 2, "total": 6},
                },
                {
                    "id": "q",
                    "tool": "complement_probability",
                    "args": {"p": {"ref": "p"}},
                },
                {
                    "id": "total",
                    "tool": "add",
                    "args": {"a": {"ref": "p"}, "b": {"ref": "q"}},
                },
            ],
        }
    )
    answer = solve(QUESTION, SETTINGS, MockProvider((raw,)), include_knowledge=False)
    assert answer.status == "solved" and answer.result == Fraction(1)
    assert answer.trace[-1].references == {"/a": "p", "/b": "q"}


def test_source_traceability_and_cli_inspect_reflect_selected_resources(
    capsys: pytest.CaptureFixture[str],
) -> None:
    from alea.cli import main

    assert main(["inspect", "--format", "json", "--no-rag", "--no-tools"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["tool_count"] == payload["source_count"] == 0
    assert (
        main(["inspect", "--format", "json", "--exclude-tool", "uniform_probability"])
        == 0
    )
    payload = json.loads(capsys.readouterr().out)
    expected_tools = set(TOOL_REGISTRY) - {"uniform_probability"}
    assert payload["tool_count"] == len(expected_tools)
    assert set(payload["tools"]) == expected_tools
    with pytest.raises(ValueError, match="Unknown tool exclusion"):
        TOOL_REGISTRY.excluding(("not_authorized",))


def test_excluding_a_source_does_not_disable_its_mathematical_tool() -> None:
    from alea.agent.provider import WIN

    answer = solve(
        WIN,
        SETTINGS,
        excluded_sources=("PROB-UNIFORM-001",),
    )
    assert answer.status == "solved" and answer.result == Fraction(1, 3)
    assert "PROB-UNIFORM-001" not in answer.retrieved_sources
    assert answer.trace[0].source is None


def test_solve_and_interactive_apply_the_same_resource_switches(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from io import StringIO

    from alea.agent.provider import WIN
    from alea.cli import main

    assert (
        main(
            [
                "solve",
                "--profile",
                "mock",
                "--no-rag",
                "--demo",
                "win",
                "--format",
                "json",
            ]
        )
        == 0
    )
    packet = json.loads(capsys.readouterr().out)
    assert packet["result"] == {"numerator": 1, "denominator": 3}
    assert packet["retrieved_sources"] == []

    monkeypatch.setattr("sys.stdin", StringIO(WIN + "\n/quit\n"))
    assert (
        main(["interactive", "--profile", "mock", "--no-rag", "--format", "json"]) == 0
    )
    packet = json.loads(capsys.readouterr().out.splitlines()[0])
    assert packet["result"] == {"numerator": 1, "denominator": 3}
    assert packet["retrieved_sources"] == []


@pytest.mark.parametrize("demo", ["win", "loss", "mean", "variance"])
@pytest.mark.parametrize("knowledge", [False, True])
def test_scripted_demo_without_tools(
    demo: str, knowledge: bool
) -> None:
    from alea.agent.provider import DEMO_QUESTIONS

    answer = solve(
        DEMO_QUESTIONS[demo],
        SETTINGS,
        MockProvider(),
        registry=ToolRegistry({}),
        include_knowledge=knowledge,
        policy="experimental",
    )
    assert answer.status == "unsupported"
    assert not answer.trace


@pytest.mark.parametrize(
    "demo,tool",
    [
        ("win", "uniform_probability"),
        ("loss", "complement_probability"),
        ("mean", "expectation"),
        ("variance", "variance"),
    ],
)
def test_scripted_demo_with_missing_required_tool(
    demo: str, tool: str
) -> None:
    from alea.agent.provider import DEMO_QUESTIONS

    answer = solve(
        DEMO_QUESTIONS[demo],
        SETTINGS,
        MockProvider(),
        registry=TOOL_REGISTRY.excluding((tool,)),
    )
    assert answer.status == "unsupported"
    assert not answer.trace
