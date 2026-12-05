"""Review completed pilot answers and report paired mathematical correctness."""

import argparse
import json
from collections import Counter
from dataclasses import replace
from itertools import product
from pathlib import Path

from alea.config import load_settings
from alea.evaluation.figures import plot_rates
from alea.evaluation.paired import contrasts
from alea.evaluation.pilot import select_pilot
from alea.evaluation.reference import load_reference
from alea.evaluation.run import Prediction, metrics
from alea.evaluation.scoring import ratio
from alea.reasoning.artifact import sha256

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
    dataset = load_reference(directory, "development")
    if (
        manifest["split"] != "dev"
        or manifest["dataset_sha256"] != dataset.fingerprint
        or manifest["dataset"] != dataset.provenance
        or manifest["model"]["backend"] not in ("local_llama", "openai_compatible")
    ):
        raise ValueError("Expected results from a real reference development campaign")
    seed = manifest["evaluation_seed"]
    questions, selection = select_pilot(dataset, seed)
    if selection != manifest.get("selection"):
        raise ValueError("Run selection does not match the frozen pilot")
    rows = [Prediction(**item) for item in result["predictions"]]
    trial_ids = {(r.id, r.mode, r.repetition) for r in rows}
    if len(trial_ids) != len(rows) or trial_ids != set(
        product(
            (q.id for q in questions), manifest["modes"], range(manifest["repetitions"])
        )
    ):
        raise ValueError("Expected a complete, paired pilot")

    by_id = {q.id: q for q in questions}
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
                    "proposal": row.solution
                    if row.solution is not None
                    else {
                        "result": row.result,
                        "message": row.message,
                    },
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
        labels = [values for i, values in outcomes.items() if solved[i].mode == mode]
        stats = metrics([row for row in reviewed if row.mode == mode])
        for field in FIELDS[1:]:
            counts = Counter(values[field] for values in labels)
            stats[field] = {
                "rate": ratio(counts[True], counts[True] + counts[False]),
                "reviewed": counts[True] + counts[False],
            }
        summary[mode] = stats
    if figure is not None:
        plot_rates(
            figure,
            "Independently reviewed development pilot",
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
        "results_sha256": digest,
        "annotations_sha256": sha256(annotation_bytes),
        "reviewed_answers": len(outcomes),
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
