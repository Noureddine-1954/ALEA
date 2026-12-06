"""Summarize matched Moulinette reports and plot recorded observations."""

import argparse
import json
from collections import Counter
from dataclasses import replace
from importlib import import_module
from pathlib import Path
from typing import Any

from alea.evaluation.dataset import load_cases
from alea.evaluation.moulinette import ARMS
from alea.evaluation.run import Prediction, metrics


def export(destination: Path, reports: list[Path], cases: Path | None = None) -> None:
    dataset_hash, exercise_rows = load_cases(cases) if cases else (None, [])
    difficulties = {row.id: row.difficulty for row in exercise_rows}
    figure_type = import_module("matplotlib.figure").Figure
    destination.mkdir(parents=True, exist_ok=True)
    figure = figure_type(figsize=(16, 12), layout="constrained")
    axes = figure.subplots(3, 3).flat
    signature = None
    summaries: dict[str, object] = {}
    failure_counts: list[dict[str, float]] = []
    for index, path in enumerate(reports, 1):
        report = json.loads(path.read_text())
        manifest = report["manifest"]
        current = tuple(
            manifest[key]
            for key in ("dataset_sha256", "evaluation_seed", "modes", "repetitions")
        )
        rows = [Prediction(**row) for row in report["predictions"]]
        if dataset_hash is not None:
            if manifest["dataset_sha256"] != dataset_hash:
                raise ValueError(
                    "Difficulty source does not match the recorded dataset"
                )
            rows = [replace(row, difficulty=difficulties[row.id]) for row in rows]
        paired = {(row.id, row.mode, row.repetition) for row in rows}
        if len(paired) != len(rows) or set(manifest["modes"]) != set(ARMS):
            raise ValueError("Expected complete paired A–D observations")
        if any(
            {row.mode for row in rows if (row.id, row.repetition) == key} != set(ARMS)
            for key in {(row.id, row.repetition) for row in rows}
        ):
            raise ValueError("Missing paired observations")
        if signature is not None and signature != (current, paired):
            raise ValueError("Reports use different trial schedules or datasets")
        signature = current, paired
        interruptions = [Prediction(**row) for row in report.get("interruptions", [])]
        all_attempts = rows + interruptions
        label = f"{index}: {manifest['model']['id']}"
        overall = metrics(rows)
        usage = metrics(all_attempts)
        correct = sum(row.correct is True for row in rows)
        known_tokens = sum(
            (row.prompt_tokens or 0) + (row.completion_tokens or 0)
            for row in all_attempts
        )
        unknown = usage["unknown_usage_attempts"]
        token_ratio = known_tokens / correct if correct else None
        chapter = {
            key: metrics([row for row in rows if row.chapter == key])
            for key in sorted({row.chapter for row in rows})
        }
        arms = {arm: metrics([row for row in rows if row.mode == arm]) for arm in ARMS}
        failures = Counter(
            r.operational_failure
            for r in all_attempts
            if r.operational_failure is not None
        )
        failure_counts.append(
            {name: n / len(all_attempts) for name, n in failures.items()}
        )
        summaries[label] = {
            "source": str(path),
            "trials": len(rows),
            "settings": manifest["model"],
            "overall": overall,
            "chapters": chapter,
            "arms": arms,
            "families": {
                family: metrics([row for row in rows if row.family == family])
                for family in sorted({row.family for row in rows})
            },
            "difficulty": {
                level: metrics(
                    [row for row in rows if (row.difficulty or "unknown") == level]
                )
                for level in sorted({row.difficulty or "unknown" for row in rows})
            },
            "paired_family_contrasts": report.get("paired_family_contrasts"),
            "latency_seconds": [r.seconds for r in rows],
            "reported_tokens_per_trial": [
                r.prompt_tokens + r.completion_tokens
                if r.prompt_tokens is not None and r.completion_tokens is not None
                else None
                for r in all_attempts
            ],
            "usage": usage,
            "interruptions": dict(
                Counter(row.operational_failure for row in interruptions)
            ),
            "known_tokens_per_match_lower_bound": token_ratio,
        }
        agreement, coverage = overall["overall_correctness"], overall["coverage"]
        axes[0].bar(index, agreement)
        for axis, groups in ((axes[1], chapter), (axes[2], arms)):
            axis.plot(
                list(groups),
                [item["overall_correctness"] for item in groups.values()],
                marker="o",
                label=label,
            )
        axes[3].bar(index, usage["known_prompt_tokens"], label=label)
        axes[3].bar(
            index,
            usage["known_completion_tokens"],
            bottom=usage["known_prompt_tokens"],
            fill=False,
            hatch="//",
        )
        if token_ratio is not None:
            axes[4].bar(index, token_ratio, hatch="//" if unknown else "")
        axes[5].scatter(known_tokens, agreement, label=label)
        axes[6].scatter(coverage, agreement, label=label)
        timings = [row.seconds for row in rows]
        if timings:
            axes[7].boxplot(timings, positions=[index])
    bottom = [0.0] * len(failure_counts)
    positions = range(1, len(failure_counts) + 1)
    for category in sorted({name for row in failure_counts for name in row}):
        shares = [row.get(category, 0.0) for row in failure_counts]
        axes[8].bar(positions, shares, bottom=bottom, label=category)
        bottom = [a + b for a, b in zip(bottom, shares, strict=True)]
    if any(failure_counts):
        axes[8].legend(fontsize="small")
    titles = (
        "Numerical agreement",
        "Agreement by chapter",
        "Agreement by arm",
        "Reported input and output tokens (hatched output)",
        "Reported tokens per match (hatched if incomplete)",
        "Agreement vs reported tokens",
        "Agreement vs coverage",
        "Trial latency (seconds)",
        "Operational failure share (includes interruptions)",
    )
    for axis, title in zip(axes, titles, strict=True):
        axis.set_title(title)
    axes[5].set_xlabel("Recorded tokens (lower bound when usage is missing)")
    axes[6].set_xlabel("Answered share")
    for axis in (axes[0], axes[1], axes[2], axes[5], axes[6]):
        axis.set_ylim(0, 1)
    for axis in (axes[0], axes[3], axes[4], axes[7], axes[8]):
        axis.set_xlabel("Configuration index")
    for axis in (axes[1], axes[2], axes[5], axes[6]):
        axis.legend(fontsize="small")
    assert signature is not None
    figure.suptitle(
        f"Moulinette development · {len(signature[1])} paired trials per run\n"
        "Numerical scoring · review pending · token totals exclude unknown usage"
    )
    figure.savefig(destination / "efficiency.svg")
    (destination / "efficiency.json").write_text(json.dumps(summaries, indent=2) + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    parser.add_argument("reports", type=Path, nargs="+")
    parser.add_argument(
        "--cases", type=Path, help="Matched case file for difficulty strata"
    )
    args: Any = parser.parse_args()
    export(args.destination, args.reports, args.cases)


if __name__ == "__main__":
    main()
