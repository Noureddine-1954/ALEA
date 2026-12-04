"""Headless export, provenance, mathematical preparation and CLI checks."""

import json
from dataclasses import replace
from pathlib import Path

import pytest

from alea.agent import solve
from alea.agent.provider import MockProvider
from alea.cli import main
from alea.config import load_settings
from alea.solution import (
    Branch,
    Comparison,
    Curve,
    Distribution,
    Histogram,
    Interval,
    MassPlot,
    Point,
    Rational,
    Region,
    Solution,
    Tree,
)
from alea.visualization import _prepare, export, read_solution

ROOT = Path(__file__).resolve().parents[1]
SETTINGS = load_settings(ROOT / "config/default.toml", environ={})


def _mpl(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MPLCONFIGDIR", str(tmp_path / "mpl"))
    monkeypatch.delenv("DISPLAY", raising=False)
    pytest.importorskip("matplotlib")


def _solution(tool: str, args: dict[str, object], question: str) -> Solution:
    raw = json.dumps(
        {
            "status": "ready",
            "assumptions": [],
            "answer_ref": "answer",
            "steps": [{"id": "answer", "tool": tool, "args": args}],
        }
    )
    answer = solve(question, SETTINGS, MockProvider((raw,)), include_knowledge=False)
    assert answer.status == "solved", answer.message
    return answer.solution()


def _law() -> Solution:
    return _solution(
        "induced_distribution",
        {
            "values": [0, 1, 2],
            "masses": [
                {"numerator": 1, "denominator": 4},
                0,
                {"numerator": 3, "denominator": 4},
            ],
        },
        "Induce a finite distribution law.",
    )


def test_all_graph_variants_and_stable_exports(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _mpl(tmp_path, monkeypatch)
    pdf = Curve("pdf", (Point(0, 1), Point(1, 1)))
    cdf = Curve("cdf", (Point(0, 0), Point(1, 1)))
    observation = Curve("convergence", (Point(1, 0), Point(4, Rational(1, 2))))
    histogram = Histogram("histogram", (0, 1, 3), (2, 4))
    tree = Tree("probability_tree", "root", (Branch("root", "child", 1),))
    comparison = Comparison("comparison", (pdf, pdf), ("model A", "model B"))
    region = Region("shaded_region", pdf, Interval("interval", 0, 1, True, True))
    law = _law().result
    assert isinstance(law, Distribution)
    solution = replace(
        _law(),
        graphs=(
            MassPlot("pmf", law),
            pdf,
            cdf,
            observation,
            histogram,
            tree,
            comparison,
            region,
        ),
    )
    original = solution.dumps()
    a = export(solution, tmp_path / "a", ("png", "svg"), observations=True)
    b = export(solution, tmp_path / "b", ("png", "svg"), observations=True)
    assert original == solution.dumps()
    assert len(a) == 18
    assert {x.kind for x in a} == {
        "pmf",
        "discrete_cdf",
        "pdf",
        "cdf",
        "convergence",
        "histogram",
        "probability_tree",
        "comparison",
        "shaded_region",
    }
    for first, second in zip(a, b, strict=True):
        assert Path(first.path).read_bytes() == Path(second.path).read_bytes()
        if first.format == "png":
            assert Path(first.path).read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
        else:
            assert "<svg" in Path(first.path).read_text()
    assert all(
        item.provenance
        == (
            "recorded_tool"
            if item.kind in {"pmf", "discrete_cdf"}
            else "observations"
            if item.kind in {"histogram", "convergence"}
            else "supplied"
        )
        for item in a
    )


def test_exact_density_segments_highlight_and_no_silent_sampling() -> None:
    solution = _solution(
        "piecewise_density_interval",
        {
            "pieces": [
                [0, 1, {"numerator": 1, "denominator": 3}],
                [1, 2, {"numerator": 2, "denominator": 3}],
            ],
            "lower": 0,
            "upper": 2,
        },
        "Integrate a normalized piecewise Bernstein density over an interval.",
    )
    assert _prepare(solution, False, False) == []
    plot, cdf = _prepare(solution, True, False)
    assert plot.origin == "authorized_sampling" and isinstance(plot.graph, Region)
    assert plot.segments[0][-1] == Point(1, Rational(1, 3))
    assert plot.segments[1][0] == Point(1, Rational(2, 3))
    assert plot.probability == Rational(1, 1) and cdf.omitted == 0
    disabled = replace(
        solution,
        resources=replace(
            solution.resources,
            authorized_tools=("piecewise_density_interval",),
            candidates=(),
        ),
    )
    assert _prepare(disabled, True, False) == []


def test_normal_plot_has_finite_range_and_omitted_mass() -> None:
    solution = _solution(
        "normal_interval",
        {"lower": -1, "upper": 1, "mean": 0, "sigma": 1},
        "Find a normal interval probability.",
    )
    plot, cdf = _prepare(solution, True, False)
    assert plot.windowed and cdf.windowed
    assert plot.omitted is not None and plot.probability is not None
    assert plot.segments[0][0].x == -4 and plot.segments[0][-1].x == 4
    assert "normal_interval" in plot.tools


def test_checked_tree_projection_preserves_selection() -> None:
    solution = _solution(
        "rooted_tree_event_probability",
        {
            "parents": [0, 0],
            "conditional_masses": [
                {"numerator": 1, "denominator": 3},
                {"numerator": 2, "denominator": 3},
            ],
            "leaves": [1],
        },
        "Find a rooted probability tree leaf mass.",
    )
    (plot,) = _prepare(solution, False, False)
    assert isinstance(plot.graph, Tree)
    assert plot.selected == ("1",)
    assert plot.probability == Rational(1, 3)
    assert plot.graph.branches[0].conditional_mass == Rational(1, 3)


def test_cli_offline_render_and_path_safety(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _mpl(tmp_path, monkeypatch)
    source = tmp_path / "solution.json"
    solution = _law()
    source.write_text(json.dumps({"solution": json.loads(solution.dumps())}))
    directory = tmp_path / "out"
    assert read_solution(source) == solution

    def fail_inference(*args: object, **kwargs: object) -> None:
        pytest.fail("Rendering an existing solution must not call solve")

    monkeypatch.setattr("alea.cli.solve", fail_inference)
    args = [
        "render-graphs",
        str(source),
        "--graph-dir",
        str(directory),
        "--format",
        "json",
    ]
    assert main(args) == 0
    data = json.loads(capsys.readouterr().out)
    assert [a["kind"] for a in data["graph_export"]["artifacts"]] == [
        "pmf",
        "discrete_cdf",
    ]
    first = directory / "graph-001-pmf.png"
    original = first.read_bytes()
    assert main(args) == 4
    assert first.read_bytes() == original
    capsys.readouterr()
    disabled = tmp_path / "disabled"
    assert main(args + ["--no-graphs", "--graph-dir", str(disabled)]) == 0
    assert not disabled.exists()
    outside = tmp_path / "outside"
    outside.write_text("keep")
    attacked = tmp_path / "attacked"
    attacked.mkdir()
    (attacked / "graph-002-discrete_cdf.png").symlink_to(outside)
    with pytest.raises(FileExistsError):
        export(solution, attacked)
    assert outside.read_text() == "keep"
    assert not (attacked / "graph-001-pmf.png").exists()


def test_solve_graph_export_is_opt_in(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _mpl(tmp_path, monkeypatch)
    solution = _law()

    # Use a real deterministic answer from the existing solve API.
    reply = json.dumps(
        {
            "status": "ready",
            "assumptions": [],
            "answer_ref": "law",
            "steps": [
                {
                    "id": "law",
                    "tool": "induced_distribution",
                    "args": {"values": [0], "masses": [1]},
                },
            ],
        }
    )
    answer = solve(
        "Induce a finite distribution law.",
        SETTINGS,
        MockProvider((reply,)),
        include_knowledge=False,
    )
    assert answer.solution().result != solution.result
    monkeypatch.setattr("alea.cli.solve", lambda *args, **kwargs: answer)
    directory = tmp_path / "opt-in"
    args = ["solve", "question", "--format", "json", "--graph-dir", str(directory)]
    assert main(args) == 0
    baseline = json.loads(capsys.readouterr().out)
    assert "graph_export" not in baseline and not directory.exists()
    assert main(args + ["--graphs", "--graph-format", "svg"]) == 0
    exported = json.loads(capsys.readouterr().out)
    assert exported["solution"] == baseline["solution"]
    assert exported["graph_export"]["status"] == "rendered"
    assert (directory / "graph-002-discrete_cdf.svg").exists()
