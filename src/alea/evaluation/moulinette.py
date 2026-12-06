"""Generate exact probability exercises and run the existing paired evaluator."""

import argparse
import copy
import json
import os
import sys
from fractions import Fraction
from pathlib import Path
from random import Random
from time import monotonic, sleep
from typing import Any, cast

from alea.config import load_settings
from alea.evaluation.figures import plot_rates
from alea.evaluation.moulinette_reference import (
    calculate as reference_calculate,
)
from alea.evaluation.moulinette_reference import (
    calculate_composite as composite_reference,
)
from alea.evaluation.run import Mode, run
from alea.registry import TOOL_REGISTRY
from alea.settings import Backend, MathSettings, Settings

ARMS: tuple[Mode, ...] = ("A", "B", "C", "D")
_NON_SCALAR = {
    "binomial_expansion",
    "event_union",
    "event_intersection",
    "event_difference",
    "event_complement",
    "induced_distribution",
    "affine_distribution",
}
_ARITHMETIC = {
    "add",
    "subtract",
    "multiply",
    "divide",
    "power",
    "sum_exact",
}
_DIFFICULTY_ADVANCED = {
    "bayes",
    "inclusion_exclusion",
    "finite_event_independence",
    "rooted_tree_event_probability",
    "piecewise_density_moment",
    "discrete_centered_moment",
    "normal_quantile",
    "exponential_quantile",
}
_DIFFICULTY_INTRODUCTORY = {
    "count_product",
    "ordered_with_replacement",
    "arrangement",
    "factorial",
    "combination",
    "power_set_size",
    "uniform_probability",
    "complement_probability",
    "bernoulli_pmf",
    "discrete_pmf",
    "uniform_cdf",
    "uniform_mean",
    "exponential_mean",
    "normal_mean",
}


def _chapter(name: str, source: str) -> str:
    if source.startswith("COMB-"):
        return "COMB"
    if source.startswith(("PROB-", "COND-")):
        return "PROB"
    if source.startswith("RV-CONTINUOUS") or name.startswith(
        ("uniform_", "exponential_", "normal_")
    ):
        return "CONTINUOUS"
    return "DISCRETE"


def tool_families() -> list[dict[str, object]]:
    """Return the 75 scalar probability tasks backed by distinct tools."""
    families: list[dict[str, object]] = []
    for name, tool in TOOL_REGISTRY.items():
        if name in _ARITHMETIC | _NON_SCALAR:
            continue
        example = tool.examples[0]
        if not isinstance(example.result, (int, float, Fraction, bool)):
            continue
        source = tool.source_ids[0]
        families.append(
            {
                "id": f"tool-{name}",
                "name": name,
                "chapter": _chapter(name, source),
                "concepts": (source,),
                "description": tool.description,
                "formula": tool.formula,
                "arguments": dict(example.arguments),
                "difficulty": (
                    "advanced"
                    if name in _DIFFICULTY_ADVANCED
                    else "introductory"
                    if name in _DIFFICULTY_INTRODUCTORY
                    else "intermediate"
                ),
                "multi_step": False,
            }
        )
    return families


def _variants(name: str, original: dict[str, Any], offset: int) -> dict[str, Any]:
    """Change exercise data while preserving common mathematical premises."""
    args = copy.deepcopy(original)
    scale = Fraction(1, offset + 1)
    for key, value in tuple(args.items()):
        if isinstance(value, bool):
            continue
        if isinstance(value, int):
            args[key] = value + offset
        elif isinstance(value, Fraction):
            args[key] = value * scale
        elif isinstance(value, float):
            args[key] = value / (offset + 1)
        elif key == "distribution":
            args[key] = tuple((Fraction(x) + offset, p) for x, p in value)
        elif key == "pieces":
            args[key] = tuple(
                (Fraction(piece[0]) + offset, Fraction(piece[1]) + offset, *piece[2:])
                for piece in value
            )
        elif key in {"masses", "partition"}:
            # These structured inputs carry normalization/partition constraints;
            # exercise-specific valid alternatives are produced below.
            pass
        elif key in {
            "event",
            "cells",
            "evidence",
            "events",
            "parents",
            "conditional_masses",
        }:
            pass
        elif key == "leaves":
            args[key] = (2 + offset % 2,)
        elif key in {"branches", "paths", "choices", "multiplicities"}:
            args[key] = _shift_integers(value, offset)
    if name in {
        "finite_event_probability",
        "partition_event_probability",
        "partition_posterior",
    }:
        q = Fraction(offset + 1, offset + 2)
        args["masses"] = (q, 1 - q)
    if name in {"total_probability", "bayes"}:
        q = Fraction(offset + 1, offset + 2)
        args["partition"] = ((Fraction(1, 2), q), (Fraction(1, 2), 1 - q))
    if name == "finite_event_independence":
        p = Fraction(offset + 1, offset + 4)
        q = Fraction(offset + 2, offset + 5)
        args["masses"] = (p * q, p * (1 - q), (1 - p) * q, (1 - p) * (1 - q))
    if name == "is_independent":
        p = Fraction(offset + 1, offset + 3)
        args.update(p_a=p, p_b=p, p_ab=p * p)
    if name == "union_probability":
        p = Fraction(offset + 1, offset + 3)
        args.update(p_a=p, p_b=p, p_ab=p * p)
    if name == "inclusion_exclusion":
        p = Fraction(offset + 1, 3 * (offset + 2))
        args.update(p_a=p, p_b=p, p_c=p, p_ab=0, p_ac=0, p_bc=0, p_abc=0)
    if name == "binomial_evaluate":
        args.update(a=Fraction(1, offset + 2), b=Fraction(1, 3), n=offset + 2)
    if name in {"tree_path_probability", "tree_event_probability"}:
        tuple_key = "branches" if name == "tree_path_probability" else "paths"
        args[tuple_key] = tuple(Fraction(x) * scale for x in original[tuple_key])
    if name == "rooted_tree_event_probability":
        p = Fraction(offset + 1, offset + 3)
        q = Fraction(offset + 2, offset + 4)
        args["conditional_masses"] = (p, 1 - p, q, 1 - q)
        args["leaves"] = (3 + offset % 2,)
    if name == "discrete_interval":
        args.update(lower=offset, upper=offset + 1)
    if name == "discrete_pmf":
        args["x"] = offset + 1
    if name == "discrete_cdf":
        args["x"] = offset
    if name == "event_cardinality":
        args["event"] = (offset, offset + 3)
    if name in {"uniform_pdf", "uniform_cdf", "uniform_survival"}:
        args.update(a=offset, b=offset + 2, x=offset + 1)
    if name == "uniform_interval":
        args.update(a=offset, b=offset + 4, lower=offset + 1, upper=offset + 3)
    if name in {"uniform_mean", "uniform_variance"}:
        args.update(a=offset, b=offset + 4)
    if name == "uniform_quantile":
        args.update(a=offset, b=offset + 4, p=Fraction(offset + 1, offset + 3))
    if name in {
        "piecewise_density_pdf",
        "piecewise_density_cdf",
        "piecewise_density_interval",
    }:
        args["pieces"] = ((offset, offset + 1, 0, 2),)
        if name == "piecewise_density_pdf":
            args["x"] = Fraction(2 * offset + 1, 2)
        elif name == "piecewise_density_cdf":
            args["x"] = Fraction(2 * offset + 1, 2)
        else:
            args.update(lower=offset, upper=Fraction(2 * offset + 1, 2))
    if name in {"partition_event_probability", "partition_posterior"}:
        args.update(cells=((0,), (1,)), evidence=(1,))
    if name == "finite_event_probability":
        args["event"] = (1,)
    if name == "bayes":
        args["index"] = offset % 2
    if name == "partition_posterior":
        args["index"] = offset % 2
    if name == "exponential_survival":
        args["rate"] = Fraction(1, offset + 1)
        args["x"] = offset + 1
    if name in {"poisson_cdf", "poisson_survival"}:
        args["k"] = offset
        args["rate"] = Fraction(offset + 1)
    return args


def _shift_integers(value: Any, amount: int) -> Any:
    if isinstance(value, bool):
        return value
    if isinstance(value, int):
        return value + amount
    if isinstance(value, tuple):
        return tuple(_shift_integers(item, amount) for item in value)
    return value


def _tool_case(family: dict[str, object], offset: int) -> dict[str, object]:
    name = str(family["name"])
    args = _variants(name, family["arguments"], offset)  # type: ignore[arg-type]
    expected = reference_calculate(name, args)
    tool = TOOL_REGISTRY[name]
    actual = tool.call(args, limits=MathSettings())
    approximate = type(expected) is float
    if not _same_result(actual, expected, approximate):
        raise ValueError(f"Independent reference mismatch for family {name}")
    question = (
        f"{family['description']} Given these model data "
        f"{json.dumps(args, default=str, sort_keys=True)}, "
        "derive the requested quantity. Show the governing formula and result."
    )
    return {
        "family": f"moulinette-{family['id']}",
        "oracle_id": name,
        "chapter": family["chapter"],
        "concept_ids": family["concepts"],
        "difficulty": family["difficulty"],
        "multi_step": False,
        "question": question,
        "expected": expected if type(expected) is bool else str(expected),
        "approximate": approximate,
        "oracle": f"Independent formula/enumeration: {family['formula']}",
        "oracle_arguments": _jsonable(args),
    }


def _same_result(actual: object, expected: object, approximate: bool) -> bool:
    if type(expected) is bool:
        return actual is expected
    if approximate:
        if not isinstance(actual, (int, float, Fraction)) or not isinstance(
            expected, (int, float, Fraction)
        ):
            return False
        try:
            return abs(float(actual) - float(expected)) <= max(
                1e-9, abs(float(expected)) * 1e-8
            )
        except (TypeError, ValueError, OverflowError):
            return False
    if not isinstance(actual, (int, float, Fraction)) or not isinstance(
        expected, (int, float, Fraction)
    ):
        return False
    try:
        return Fraction(actual) == Fraction(expected)
    except (TypeError, ValueError, ZeroDivisionError):
        return False


def _jsonable(value: Any) -> Any:
    if isinstance(value, Fraction):
        return str(value)
    if isinstance(value, tuple):
        return [_jsonable(item) for item in value]
    if isinstance(value, list):
        return [_jsonable(item) for item in value]
    if isinstance(value, dict):
        return {key: _jsonable(item) for key, item in value.items()}
    return value


def _composite_families() -> list[dict[str, object]]:
    rows = (
        (
            "urn-conditional",
            "urn_conditional_red_green",
            "PROB",
            ("COND-CONDITIONAL-001", "DIST-HYPERGEOMETRIC-001"),
            "advanced",
            "Condition on at least one green ball, then find the probability "
            "that a simultaneous draw contains at least two red balls.",
        ),
        (
            "three-colors",
            "three_color_one_each",
            "COMB",
            ("COMB-COMBINATION-001", "PROB-UNIFORM-001"),
            "intermediate",
            "Count favorable unordered draws containing one ball of each color, "
            "then divide by all possible draws.",
        ),
        (
            "bayes-total",
            "bayes_total_two_sources",
            "PROB",
            ("COND-TOTAL-001", "COND-BAYES-001"),
            "advanced",
            "Calculate total evidence probability, then apply Bayes' theorem "
            "to find the posterior probability of the first source.",
        ),
        (
            "tree-event",
            "tree_event_two_branches",
            "PROB",
            ("COND-PATH-001", "COND-TREE-001"),
            "intermediate",
            "Multiply conditional probabilities along two tree paths and add "
            "their disjoint probabilities.",
        ),
        (
            "discrete-moments",
            "discrete_moments_three_points",
            "DISCRETE",
            ("RV-PMF-001", "RV-EXPECTATION-001", "RV-VARIANCE-001"),
            "advanced",
            "Complete a three-point probability distribution, calculate its "
            "expectation, and then calculate its variance.",
        ),
        (
            "affine-moments",
            "affine_mean_variance",
            "DISCRETE",
            ("RV-LAW-001", "RV-EXPECTATION-001", "RV-VARIANCE-001"),
            "intermediate",
            "Apply an affine transformation to a random variable and use the "
            "transformed distribution to find its variance.",
        ),
        (
            "binomial-tail",
            "binomial_upper_tail",
            "DISCRETE",
            ("DIST-BINOMIAL-001", "DIST-BINOMIAL-RANGE-001"),
            "intermediate",
            "Model independent Bernoulli trials with a binomial law and sum "
            "masses for at least the stated number of successes.",
        ),
        (
            "hypergeometric",
            "hypergeometric_event_from_counts",
            "DISCRETE",
            ("COMB-COMBINATION-001", "DIST-HYPERGEOMETRIC-001"),
            "intermediate",
            "Count favorable samples without replacement and divide by the "
            "total number of samples.",
        ),
        (
            "poisson-complement",
            "poisson_nonzero_complement",
            "DISCRETE",
            ("DIST-POISSON-001", "PROB-COMPLEMENT-001"),
            "intermediate",
            "Use the Poisson probability of zero occurrences and the complement "
            "rule to find the probability of at least one occurrence.",
        ),
        (
            "piecewise-density",
            "normalized_linear_density_interval",
            "CONTINUOUS",
            ("RV-CONTINUOUS-DENSITY-001",),
            "advanced",
            "Normalize a linear density on a finite interval, then integrate it "
            "over the upper half of its support.",
        ),
        (
            "exponential-memoryless",
            "exponential_memoryless",
            "CONTINUOUS",
            ("DIST-EXP-CDF-001", "COND-CONDITIONAL-001"),
            "intermediate",
            "Use the exponential survival function and memoryless property for "
            "a conditional waiting-time probability.",
        ),
        (
            "normal-cdf",
            "normal_standardize_then_cdf",
            "CONTINUOUS",
            ("DIST-NORMAL-CDF-001",),
            "intermediate",
            "Standardize an observation to a z-score, then evaluate its "
            "cumulative probability under the standard normal law.",
        ),
        (
            "union-conditional",
            "event_union_then_conditional",
            "PROB",
            ("PROB-UNION-001", "COND-CONDITIONAL-001"),
            "advanced",
            "Calculate a union probability, then condition on that union to "
            "find the probability of one event.",
        ),
        (
            "multinomial-probability",
            "multinomial_allocation_probability",
            "COMB",
            ("COMB-MULTINOMIAL-001", "PROB-UNIFORM-001"),
            "intermediate",
            "Count category allocations with a multinomial coefficient and "
            "divide by all equally likely ordered outcomes.",
        ),
        (
            "event-union-space",
            "finite_event_union_probability",
            "PROB",
            ("PROB-SET-OPS-001", "PROB-SPACE-001"),
            "intermediate",
            "Find the union of two events in a finite weighted sample space, "
            "then sum the masses of its outcomes.",
        ),
        (
            "event-complement-space",
            "finite_event_complement_probability",
            "PROB",
            ("PROB-SET-OPS-001", "PROB-COMPLEMENT-001"),
            "intermediate",
            "Find the complement of an event in a finite sample space, then "
            "calculate its probability from the outcome masses.",
        ),
    )
    return [
        {
            "id": f"compose-{slug}",
            "name": name,
            "chapter": chapter,
            "concepts": concepts,
            "difficulty": difficulty,
            "description": description,
            "multi_step": True,
        }
        for slug, name, chapter, concepts, difficulty, description in rows
    ]


def _composite_arguments(name: str, v: int) -> dict[str, object]:
    if name == "urn_conditional_red_green":
        return {
            "red": 5 + v % 8,
            "blue": 4 + (v * 3) % 7,
            "green": 2 + (v * 5) % 6,
            "draws": 3,
        }
    if name == "three_color_one_each":
        return {"red": 2 + v % 9, "blue": 3 + (v * 2) % 8, "green": 1 + (v * 3) % 7}
    if name == "bayes_total_two_sources":
        return {
            "prior": Fraction(v + 1, v + 5),
            "sensitivity": Fraction(v + 2, v + 3),
            "false_positive": Fraction(1, v + 10),
        }
    if name == "tree_event_two_branches":
        return {
            "first_branch": Fraction(v + 1, v + 3),
            "event_given_first": Fraction(v + 2, v + 4),
            "event_given_other": Fraction(v + 1, v + 5),
        }
    if name == "discrete_moments_three_points":
        return {"mass": Fraction(1, v + 3)}
    if name == "affine_mean_variance":
        return {"mean": v % 11 - 5, "variance": v % 7 + 1, "scale": -(v % 4 + 1)}
    if name == "binomial_upper_tail":
        return {
            "trials": v + 5,
            "lower": 2 + v % 3,
            "success_probability": Fraction(v + 1, v + 3),
        }
    if name == "hypergeometric_event_from_counts":
        return {
            "population": v + 12,
            "successes": 5 + v % 5,
            "draws": 4 + v % 3,
            "exact_successes": 1 + v % 3,
        }
    if name == "poisson_nonzero_complement":
        return {"rate": Fraction(v + 1, 3)}
    if name == "normalized_linear_density_interval":
        return {"length": v + 2}
    if name == "exponential_memoryless":
        return {"rate": Fraction(v + 1, 4), "additional_time": v + 1}
    if name == "normal_standardize_then_cdf":
        mean = Fraction(v - 5)
        sigma = Fraction(v % 5 + 1)
        z = Fraction(v % 7 - 3, 2)
        return {"mean": mean, "sigma": sigma, "value": mean + sigma * z}
    if name == "event_union_then_conditional":
        p = Fraction(v + 1, 10 * (v + 2))
        return {"p_a": p, "p_b": 2 * p, "p_intersection": 2 * p * p}
    if name == "multinomial_allocation_probability":
        return {"counts": (v + 1, v + 2, v + 3)}
    if name in {
        "finite_event_union_probability",
        "finite_event_complement_probability",
    }:
        q = Fraction(v + 1, v + 2)
        common = {"masses": (q / 3, q / 3, q / 3, 1 - q)}
        return common | (
            {"event_a": (0, 1), "event_b": (1, 2)}
            if name == "finite_event_union_probability"
            else {"event": (0, 1, 2)}
        )
    raise KeyError(name)


def _composite_case(family: dict[str, object], offset: int) -> dict[str, object]:
    name = str(family["name"])
    args = _composite_arguments(name, offset)
    expected = composite_reference(name, args)
    return {
        "family": f"moulinette-{family['id']}",
        "oracle_id": name,
        "chapter": family["chapter"],
        "concept_ids": family["concepts"],
        "difficulty": family["difficulty"],
        "multi_step": True,
        "question": (
            f"{family['description']} Given the values "
            f"{json.dumps(args, default=str, sort_keys=True)}, derive the "
            "requested result and explain each step."
        ),
        "expected": str(expected),
        "approximate": type(expected) is float,
        "oracle": (
            "Independent derivation by enumeration or "
            "probability/distribution formulas."
        ),
        "oracle_arguments": _jsonable(args),
    }


def _all_families() -> list[dict[str, object]]:
    tools = tool_families()
    if len(tools) != 75:
        raise RuntimeError(
            f"Expected 75 scalar probability tool families; found {len(tools)}"
        )
    return tools + _composite_families()


def generate(seed: int, per_chapter: int) -> list[dict[str, object]]:
    """Generate balanced exercises across distinct scalar and composite families."""
    if not 1 <= per_chapter <= 1250:
        raise ValueError("Choose 1 to 1,250 exercises per chapter")
    rng = Random(seed)
    chapters = ("COMB", "PROB", "DISCRETE", "CONTINUOUS")
    families = _all_families()
    by_chapter = {
        chapter: [family for family in families if family["chapter"] == chapter]
        for chapter in chapters
    }
    rows: list[dict[str, object]] = []
    for chapter in chapters:
        chapter_families = list(by_chapter[chapter])
        rng.shuffle(chapter_families)
        base, extra = divmod(per_chapter, len(chapter_families))
        counts = [base + int(index < extra) for index in range(len(chapter_families))]
        if per_chapter >= 2 and not any(
            count and family["multi_step"]
            for family, count in zip(chapter_families, counts, strict=True)
        ):
            composite_index = next(
                i for i, family in enumerate(chapter_families) if family["multi_step"]
            )
            donor_index = next(i for i, count in enumerate(counts) if count)
            counts[composite_index] = 1
            counts[donor_index] -= 1
        for family, count in zip(chapter_families, counts, strict=True):
            offset = accepted = attempts = 0
            seen: set[str] = set()
            while accepted < count:
                try:
                    case = (
                        _tool_case(family, offset)
                        if str(family["id"]).startswith("tool-")
                        else _composite_case(family, offset)
                    )
                except (
                    ArithmeticError,
                    IndexError,
                    TypeError,
                    ValueError,
                    OverflowError,
                ) as err:
                    offset += 1
                    attempts += 1
                    if attempts > count * 200 + 500:
                        raise ValueError(
                            f"Could not generate valid cases for {family['id']}"
                        ) from err
                    continue
                question = str(case["question"])
                if question in seen:
                    offset += 1
                    attempts += 1
                    if attempts > count * 200 + 500:
                        raise ValueError(
                            f"Family {family['id']} repeated before quota was met"
                        )
                    continue
                seen.add(question)
                case["id"] = f"ML-{family['id']}-{accepted:04d}"
                case.update(language="en", status="solved")
                rows.append(case)
                accepted += 1
                offset += 1
                attempts += 1
    rng.shuffle(rows)
    return rows


def coverage(rows: list[dict[str, object]]) -> dict[str, object]:
    """Summarize family, chapter, concept, difficulty and composition counts."""
    from collections import Counter

    families = Counter(str(row["family"]) for row in rows)
    chapters = Counter(str(row["chapter"]) for row in rows)
    concepts = Counter(
        str(concept)
        for row in rows
        for concept in cast(list[object] | tuple[object, ...], row["concept_ids"])
    )
    difficulties = Counter(str(row["difficulty"]) for row in rows)
    return {
        "exercises": len(rows),
        "family_count": len(families),
        "family_exercises_min": min(families.values(), default=0),
        "family_exercises_max": max(families.values(), default=0),
        "chapters": dict(sorted(chapters.items())),
        "concept_count": len(concepts),
        "concept_exercises": dict(sorted(concepts.items())),
        "difficulty": dict(sorted(difficulties.items())),
        "multi_step_count": sum(row["multi_step"] is True for row in rows),
        "family_matrix": [
            {
                "family": family["id"],
                "chapter": family["chapter"],
                "concept_ids": list(cast(tuple[str, ...], family["concepts"])),
                "authorized_tool": family["name"]
                if str(family["id"]).startswith("tool-")
                else None,
                "generator": "registry-backed typed arguments"
                if str(family["id"]).startswith("tool-")
                else "composite mathematical derivation",
                "independent_reference": "moulinette_reference.calculate"
                if str(family["id"]).startswith("tool-")
                else "moulinette_reference.calculate_composite",
                "difficulty": family["difficulty"],
                "multi_step": family["multi_step"],
                "observed_cases": families.get(f"moulinette-{family['id']}", 0),
            }
            for family in _all_families()
        ],
    }


def workload(settings: Settings, count: int) -> dict[str, int]:
    trials = count * len(ARMS) * settings.evaluation.repetitions
    requests = trials * (1 + settings.model.rate_limit_retries)
    return {
        "questions": count,
        "trials": trials,
        "maximum_requests": requests,
        "requested_output_token_ceiling": requests * settings.model.max_output_tokens,
        "request_bytes_ceiling": requests * settings.model.max_prompt_bytes,
        "model_context_token_ceiling": requests * settings.model.context_window,
    }


def figures(output: Path, label: str) -> None:
    report = json.loads((output / "results.json").read_text())
    for key, title in (
        ("overall_correctness", "Automatic numerical agreement"),
        ("completion_coverage_all_well_posed", "Answer coverage"),
    ):
        plot_rates(
            output / f"{key}.svg",
            f"{title} · {label}",
            {title: {arm: report["metrics"][arm][key] for arm in ARMS}},
        )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cases", type=Path)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--per-chapter", type=int, default=4)
    parser.add_argument("--profile", default="groq")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--authorize-inference", action="store_true")
    parser.add_argument("--set", action="append", default=[], metavar="KEY=VALUE")
    parser.add_argument("--pace-seconds", type=float, default=0.0)
    parser.add_argument("--request-budget", type=int)
    parser.add_argument("--output-token-budget", type=int)
    parser.add_argument("--context-token-budget", type=int)
    parser.add_argument("--full-matrix", action="store_true")
    args = parser.parse_args()
    try:
        rows = generate(args.seed, args.per_chapter)
        encoded = "".join(json.dumps(row) + "\n" for row in rows)
        overrides = dict(item.split("=", 1) for item in args.set)
        if not 0 <= args.pace_seconds <= 300 or any(
            limit is not None and limit < 0
            for limit in (
                args.request_budget,
                args.output_token_budget,
                args.context_token_budget,
            )
        ):
            raise ValueError("Invalid pacing or campaign budget")
        settings = load_settings(
            profile=args.profile,
            overrides={
                **overrides,
                "remote.allow_network": str(args.authorize_inference).lower(),
                "remote.allow_paid_requests": "false",
                "evaluation.seed": str(args.seed),
            },
        )
        if (
            args.output
            and settings.model.backend != Backend.OLLAMA
            and (not args.authorize_inference)
        ):
            raise ValueError(
                "--output requires explicit --authorize-inference for remote runs"
            )
        if args.output and (
            settings.model.backend == Backend.MOCK or settings.model.billable
        ):
            raise ValueError("Select an authorized real nonbillable profile")
        if args.cases.exists():
            if args.cases.read_text() != encoded:
                raise ValueError("Existing cases differ from this seed and size")
        else:
            args.cases.parent.mkdir(parents=True, exist_ok=True)
            with args.cases.open("x", encoding="utf-8") as stream:
                stream.write(encoded)
        print(json.dumps(workload(settings, len(rows))), flush=True)
        report = coverage(rows)
        if not args.full_matrix:
            del report["family_matrix"], report["concept_exercises"]
        print(json.dumps({"coverage": report}, sort_keys=True), flush=True)
        if args.output:
            journal = args.output / "budget-reservations.jsonl"
            reserved = 0
            if args.resume:
                if journal.exists():
                    reserved = sum(
                        int(line) for line in journal.read_text().splitlines()
                    )
                elif any(
                    log.is_file() and log.stat().st_size > 0
                    for log in (
                        args.output / "predictions.partial.jsonl",
                        args.output / "interruptions.jsonl",
                    )
                ) and any(
                    limit is not None
                    for limit in (
                        args.request_budget,
                        args.output_token_budget,
                        args.context_token_budget,
                    )
                ):
                    raise ValueError(
                        "This checkpoint predates the budget reservation journal"
                    )
            next_start = 0.0
            per_trial = 1 + settings.model.rate_limit_retries

            def admit(
                case_id: str, question: str, arm: Mode, done: int, total: int
            ) -> None:
                nonlocal reserved, next_start
                ceiling = reserved + per_trial
                limits = (
                    (args.request_budget, ceiling),
                    (
                        args.output_token_budget,
                        ceiling * settings.model.max_output_tokens,
                    ),
                    (
                        args.context_token_budget,
                        ceiling * settings.model.context_window,
                    ),
                )
                if any(limit is not None and cost > limit for limit, cost in limits):
                    raise ValueError("Campaign budget exhausted; checkpoint retained")
                sleep(max(0.0, next_start - monotonic()))
                with journal.open("a", encoding="ascii") as ledger:
                    ledger.write(f"{per_trial}\n")
                    ledger.flush()
                    os.fsync(ledger.fileno())
                reserved = ceiling
                next_start = monotonic() + args.pace_seconds
                print(f"Trial {done + 1}/{total} · {case_id} · {arm}", file=sys.stderr)

            run(
                settings,
                "dev",
                ARMS,
                args.output,
                case_file=args.cases,
                resume=args.resume,
                trial_started=admit,
            )
            figures(args.output, f"Moulinette n={len(rows)}, seed={args.seed}")
    except (ValueError, OSError) as error:
        parser.exit(2, f"Moulinette: {error}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
