"""Integration tests for the provider boundary and the public diagnostic output."""

import json
from contextlib import redirect_stderr, redirect_stdout
from dataclasses import replace
from fractions import Fraction
from io import StringIO
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from alea.agent import solve
from alea.agent.provider import LOSS, VAR, WIN, MockProvider, Request
from alea.agent.render import render
from alea.cli import main
from alea.config import load_settings
from alea.mathematics import combinatorics
from alea.registry import TOOL_REGISTRY, ToolRegistry, discover_authorized_tools
from alea.retrieval.corpus import load_corpus
from alea.solution import Quantity, Rational, Solution

ROOT = Path(__file__).resolve().parents[1]
SETTINGS = load_settings(ROOT / "config/default.toml", environ={})


def step(key: str, tool: str, **args: object) -> dict[str, object]:
    return dict(id=key, tool=tool, source=TOOL_REGISTRY[tool].source_ids[0], args=args)


def plan(*steps: dict[str, object], **extra: object) -> str:
    return json.dumps(
        dict(
            status="ready",
            assumptions=[],
            answer_ref=steps[-1]["id"],
            steps=steps,
            **extra,
        )
    )


class AgentTraceTests(TestCase):
    def test_discovered_binomial_tool_composes_and_serializes_without_rag(self) -> None:
        discovered = discover_authorized_tools((combinatorics,))
        tool = discovered["binomial_evaluate"]
        self.assertIs(tool.function, combinatorics.binomial_evaluate)
        self.assertIs(tool.function, TOOL_REGISTRY[tool.id].function)
        self.assertEqual(tool.source_ids, ("COMB-BINOMIAL-001",))
        registry = ToolRegistry(
            {tool.id: tool, "factorial": TOOL_REGISTRY["factorial"]}
        )
        raw = plan(
            dict(id="degree", tool="factorial", args={"n": 2}),
            dict(
                id="evaluate",
                tool=tool.id,
                args={
                    "a": {"numerator": -3, "denominator": 4},
                    "b": 1,
                    "n": {"ref": "degree"},
                },
            ),
        )
        answer = solve(
            "Evaluate an exact rational binomial power after finding a factorial.",
            SETTINGS,
            MockProvider((raw,)),
            registry=registry,
            include_knowledge=False,
        )
        solution = Solution.loads(answer.solution().dumps())
        self.assertEqual(solution.result, Quantity("scalar", Rational(1, 16)))
        self.assertEqual(solution.verification, "calculation_checked")
        self.assertIn("COMB-BINOMIAL-001", solution.concepts)
        self.assertEqual(solution.citations, ())
        self.assertEqual(solution.steps[-1].dependencies, ("degree",))
        self.assertEqual(solution.steps[-1].version, tool.version)

    def test_modeling_citation_and_nested_dependencies(self) -> None:
        for detailed in (True, False):
            with self.subTest(detailed=detailed):
                agent = replace(SETTINGS.agent, detailed_trace=detailed)
                answer = solve(VAR, replace(SETTINGS, agent=agent))
                self.assertEqual(answer.result, Fraction(8, 9))
                packet = json.loads(render(answer, structured=True))
                source = packet["modeling_source"]
                self.assertEqual(source["source_id"], "RV-NET-GAIN-001")
                self.assertIn(source["source_id"], packet["retrieved_sources"])
                self.assertIn(packet["evidence"], VAR)
                self.assertEqual(source["verification"], "provisional")
                row = packet["trace"][-1]
                self.assertEqual(row["tool_version"], TOOL_REGISTRY["variance"].version)
                self.assertEqual(row["arguments"] is not None, detailed)
                self.assertEqual(
                    row["references"],
                    {
                        "/distribution/0/1": "win",
                        "/distribution/1/1": "loss",
                    },
                )
                self.assertEqual(packet["verification"]["interpretation"], "unverified")

    def test_invalid_evidence_never_reaches_registry(self) -> None:
        uniform = step("p", "uniform_probability", favorable=2, total=6)
        for evidence, source in (
            ("twelve-sided", "RV-NET-GAIN-001"),
            ("double", "absent"),
        ):
            with self.subTest(evidence=evidence):
                raw = plan(uniform, grounding=dict(evidence=evidence, source=source))
                answer = solve(WIN, SETTINGS, MockProvider((raw, plan(uniform))))
                self.assertEqual(answer.status, "solved")
                self.assertEqual(answer.attempts, 2)
                self.assertEqual([r.attempt for r in answer.trace], [2])
                self.assertIsNone(answer.modeling_source)
                self.assertIn("structure:", answer.corrections[0])

    def test_failed_attempts_do_not_supply_values_to_corrections(self) -> None:
        uniform = step("win", "uniform_probability", favorable=2, total=6)
        bad = step("loss", "complement_probability", p=-1)
        loss = step("loss", "complement_probability", p={"ref": "win"})
        mock = MockProvider((plan(uniform, bad), plan(loss), plan(uniform, loss)))
        answer = solve(LOSS, SETTINGS, mock)
        self.assertEqual(answer.result, Fraction(2, 3))
        self.assertEqual([r.attempt for r in answer.trace], [1, 1, 3, 3])
        self.assertIn("loss (complement_probability)", answer.corrections[0])
        self.assertIn("reference", answer.corrections[1])

    def test_high_precision_nested_mass(self) -> None:
        numerator, denominator = 2**80 + 1, 2**81
        p = {"numerator": numerator, "denominator": denominator}
        other = step("other", "complement_probability", p=p)
        mean = step("mean", "expectation", distribution=[[1, p], [0, {"ref": "other"}]])
        other.pop("source")
        mean.pop("source")
        question = "probabilité complémentaire et espérance"
        answer = solve(question, SETTINGS, MockProvider((plan(other, mean),)))
        self.assertEqual(answer.result, Fraction(numerator, denominator))
        self.assertEqual(json.loads(render(answer, structured=True))["result"], p)

    def test_tool_selection_is_independent_of_retrieval(self) -> None:
        settings = replace(SETTINGS, rag=replace(SETTINGS.rag, top_k=1))
        answer = solve(WIN, settings)
        self.assertEqual(answer.status, "solved")
        self.assertEqual(answer.attempts, 1)
        self.assertTrue(answer.trace)

    def test_provider_timeout_is_terminal(self) -> None:
        class Unavailable(MockProvider):
            def generate(self, request: Request) -> str:
                raise TimeoutError("private diagnostic")

        answer = solve(WIN, SETTINGS, Unavailable())
        self.assertEqual(answer.status, "backend_unavailable")
        self.assertEqual(answer.attempts, 1)
        self.assertFalse(answer.trace)
        self.assertNotIn("private diagnostic", render(answer, structured=True))

    def test_negative_count_fails_verification_without_retry(self) -> None:
        raw = plan(step("count", "factorial", n=3))
        with patch("alea.registry.Tool.call", return_value=-6):
            answer = solve("Permutations", SETTINGS, MockProvider((raw,)))
        self.assertEqual(answer.status, "internal_error")
        self.assertEqual(answer.attempts, 1)
        self.assertIsNone(answer.result)
        self.assertFalse(answer.trace[0].verified)

    def test_all_registry_signatures_accept_their_wire_examples(self) -> None:
        _, concepts = load_corpus(SETTINGS.rag.course_path)
        titles = {c.source_id: c.title for c in concepts}

        def fraction(value: object) -> dict[str, int]:
            assert isinstance(value, Fraction)
            return dict(numerator=value.numerator, denominator=value.denominator)

        for name, tool in TOOL_REGISTRY.items():
            with self.subTest(tool=name):
                example = tool.examples[0]
                args = json.loads(json.dumps(dict(example.arguments), default=fraction))
                raw = plan(step("selected", name, **args))
                answer = solve(
                    titles[tool.source_ids[0]], SETTINGS, MockProvider((raw,))
                )
                self.assertEqual(answer.status, "solved")
                if isinstance(example.result, float):
                    assert isinstance(answer.result, float)
                    self.assertAlmostEqual(answer.result, example.result)
                else:
                    self.assertEqual(answer.result, example.result)

    def test_cli_named_demos_and_stdin(self) -> None:
        for demo, result in (
            ("win", (1, 3)),
            ("loss", (2, 3)),
            ("mean", (-1, 3)),
            ("variance", (8, 9)),
        ):
            with self.subTest(demo=demo), redirect_stdout(StringIO()) as out:
                self.assertEqual(main(["solve", "--demo", demo, "--format", "json"]), 0)
                packet = json.loads(out.getvalue())
                self.assertTrue(packet["scripted"])
                self.assertEqual(
                    packet["result"],
                    dict(zip(("numerator", "denominator"), result, strict=True)),
                )
        with patch("sys.stdin", StringIO(WIN)), redirect_stdout(StringIO()) as out:
            self.assertEqual(main(["solve"]), 0)
            self.assertIn("scénarisée", out.getvalue())
        with redirect_stderr(StringIO()), self.assertRaises(SystemExit):
            main(["solve", "--demo", "win", WIN])
