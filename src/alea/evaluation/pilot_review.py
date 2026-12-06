"""Review completed pilot answers and report paired mathematical correctness."""

import argparse
import json
from collections import Counter
from dataclasses import replace
from itertools import product
from pathlib import Path

from alea.config import load_settings
from alea.evaluation.figures import plot_rates
from alea.evaluation.paired import contrasts, family_success
from alea.evaluation.pilot import select_pilot, select_primary
from alea.evaluation.reference import load_reference
from alea.evaluation.run import Prediction, metrics
from alea.evaluation.scoring import ratio
from alea.reasoning.artifact import sha256
from alea.reasoning.probability import Bernoulli, empirical_probability

FIELDS = (
    "overall_correct",
    "modeling_correct",
    "tool_selection_correct",
    "parameters_correct",
)


def review(
    directory: Path,
    raw: bytes,
    annotations: Path | None = None,
    *,
    figure: Path | None = None,
) -> dict[str, object]:
    result = json.loads(raw)
    manifest = result["manifest"]
    split = manifest["split"]
    if split not in ("dev", "test"):
        raise ValueError("Expected a development or held-out reference campaign")
    dataset = load_reference(directory, "development" if split == "dev" else "held-out")
    if (
        manifest["dataset_sha256"] != dataset.fingerprint
        or manifest["dataset"] != dataset.provenance
        or manifest["model"]["backend"] not in ("local_llama", "openai_compatible")
    ):
        raise ValueError("Expected results from a real reference campaign")
    seed = manifest["evaluation_seed"]
    recorded = manifest.get("selection")
    if split == "test":
        questions, selection = select_primary(dataset)
    elif isinstance(recorded, dict) and recorded.get("method") == "all-primary-v1":
        questions, selection = select_primary(dataset)
    elif (
        isinstance(recorded, dict)
        and recorded.get("method") == "explicit-development-v1"
    ):
        eligible, _ = select_primary(dataset)
        candidates = {q.id: q for q in eligible}
        ids = recorded.get("question_ids")
        if (
            not isinstance(ids, list)
            or not ids
            or any(not isinstance(q, str) or q not in candidates for q in ids)
            or len(set(ids)) != len(ids)
        ):
            raise ValueError("Invalid explicit development scope")
        questions = [candidates[q] for q in ids]
        selection = {"method": "explicit-development-v1", "question_ids": ids}
    else:
        questions, selection = select_pilot(dataset, seed)
    if selection != recorded:
        raise ValueError("Run selection does not match the frozen reference scope")
    rows = [Prediction(**item) for item in result["predictions"]]
    trial_ids = {(r.id, r.mode, r.repetition) for r in rows}
    if len(trial_ids) != len(rows) or trial_ids != set(
        product(
            (q.id for q in questions), manifest["modes"], range(manifest["repetitions"])
        )
    ):
        raise ValueError("Expected a complete, paired pilot")

    by_id = {q.id: q for q in questions}
    if any(
        (row.family, row.chapter, row.expected_status)
        != (
            dataset.keys[row.id].family,
            dataset.keys[row.id].chapter,
            dataset.keys[row.id].status,
        )
        for row in rows
    ):
        raise ValueError("Trial annotations do not match the frozen reference scope")
    digest = sha256(raw)
    solved = {index: row for index, row in enumerate(rows) if row.status == "solved"}
    if annotations is None:
        if figure is not None:
            raise ValueError(
                "A mathematical correctness figure requires completed reviews"
            )
        entries = []
        for index, row in solved.items():
            key = dataset.keys[row.id]
            entries.append(
                {
                    "question": by_id[row.id].question,
                    "reference": {
                        "answer": key.answer,
                        "model": key.model,
                        "justification": key.justification,
                        "assumptions": key.assumptions,
                    },
                    "proposal": row.exercise or row.solution
                    if row.solution is not None
                    else {
                        "result": row.result,
                        "message": row.message,
                    },
                    "presentation": row.presentation,
                    "annotation": {"trial": index, **dict.fromkeys(FIELDS)},
                }
            )
        return {"results_sha256": digest, "entries": entries}

    annotation_bytes = annotations.read_bytes()
    packet = json.loads(annotation_bytes)
    if packet["results_sha256"] != digest:
        raise ValueError("Reviews refer to different result bytes")
    outcomes: dict[int, dict[str, bool | None]] = {}
    for entry in packet["entries"]:
        annotation = entry["annotation"]
        index = annotation["trial"]
        if (
            type(index) is not int
            or index not in solved
            or index in outcomes
            or set(annotation) != {"trial", *FIELDS}
            or any(
                annotation[f] is not None and type(annotation[f]) is not bool
                for f in FIELDS
            )
            or type(annotation["overall_correct"]) is not bool
            or type(annotation["modeling_correct"]) is not bool
        ):
            raise ValueError("Missing or invalid mathematical review")
        outcomes[index] = {field: annotation[field] for field in FIELDS}
    if outcomes.keys() != solved.keys():
        raise ValueError("Review every answered trial before computing correctness")

    reviewed = [
        replace(
            row,
            correct=outcomes[i]["overall_correct"] if i in solved else False,
            scoring_exclusion=None,
            tool_correct=outcomes[i]["tool_selection_correct"] if i in solved else None,
            parameters_correct=outcomes[i]["parameters_correct"]
            if i in solved
            else None,
        )
        for i, row in enumerate(rows)
    ]
    summary = {}
    for mode in manifest["modes"]:
        labels = {i: values for i, values in outcomes.items() if solved[i].mode == mode}
        trials = [row for row in reviewed if row.mode == mode]
        stats = metrics(trials)
        scoped = [row for row in trials if row.expected_status == "solved"]
        successes = sum(row.correct is True for row in scoped)
        model = Bernoulli(empirical_probability(successes, len(scoped)))
        stats["bernoulli"] = {
            "successes": successes,
            "trials": len(scoped),
            "mean": str(model.mean),
            "variance": str(model.variance),
        }
        cumulative_successes = 0
        cumulative = []
        for index, row in enumerate(scoped, 1):
            cumulative_successes += row.correct is True
            cumulative.append(cumulative_successes / index)
        stats["cumulative_correctness"] = cumulative
        stats["family_success"] = family_success(trials, seed=seed)
        stats["by_chapter"] = {
            chapter: metrics([row for row in trials if row.chapter == chapter])
            for chapter in sorted({row.chapter for row in trials})
        }
        modeled = [
            i for i, values in labels.items() if values["modeling_correct"] is True
        ]
        modeled_families = len({solved[i].family for i in modeled})
        modeled_successes = sum(labels[i]["overall_correct"] is True for i in modeled)
        stats["correctness_given_correct_modeling"] = {
            "reviewed": len(modeled),
            "successes": modeled_successes,
            "families": modeled_families,
            "minimum_families": 5,
            "rate": ratio(modeled_successes, len(modeled))
            if modeled_families >= 5
            else None,
        }
        for field in FIELDS[1:]:
            counts = Counter(values[field] for values in labels.values())
            stats[field] = {
                "rate": ratio(counts[True], counts[True] + counts[False]),
                "reviewed": counts[True] + counts[False],
            }
        summary[mode] = stats
    if figure is not None:
        plot_rates(
            figure,
            "Independently reviewed reference evaluation",
            {
                label: {mode: stats[key] for mode, stats in summary.items()}
                for label, key in (
                    ("Overall correctness", "overall_correctness"),
                    ("Coverage", "coverage"),
                    ("Selective accuracy", "selective_accuracy"),
                )
            },
        )
    return {
        "schema": "alea-reviewed-reference-1",
        "results_sha256": digest,
        "annotations_sha256": sha256(annotation_bytes),
        "reviewed_answers": len(outcomes),
        "split": split,
        "dataset": manifest["dataset"]["name"],
        "selection": selection["method"],
        "seed": seed,
        "model": manifest["model"]["id"],
        "metrics": summary,
        "paired_family_contrasts": contrasts(reviewed, seed=seed),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results", type=Path)
    parser.add_argument("--annotations", type=Path)
    parser.add_argument("--config", type=Path)
    parser.add_argument("--plot", type=Path)
    args = parser.parse_args()
    try:
        settings = load_settings(args.config)
        report = review(
            settings.evaluation.dataset_dir / "reference-v1",
            args.results.read_bytes(),
            args.annotations,
            figure=args.plot,
        )
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.error(str(error))
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
