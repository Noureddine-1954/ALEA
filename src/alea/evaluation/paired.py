"""Paired numeric correctness contrasts with family-cluster resampling."""

from collections import defaultdict
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from itertools import combinations
from random import Random
from statistics import fmean
from typing import Protocol


class Trial(Protocol):
    @property
    def id(self) -> str: ...
    @property
    def mode(self) -> str: ...
    @property
    def repetition(self) -> int: ...
    @property
    def family(self) -> str: ...
    @property
    def correct(self) -> bool | None: ...
    @property
    def expected_status(self) -> str: ...


@dataclass(frozen=True)
class Contrast:
    reference: str
    treatment: str
    paired_trials: int
    excluded_pairs: int
    families: int
    wins: int
    losses: int
    family_macro_delta: float | None
    descriptive_interval95: tuple[float, float] | None


def _family_interval(
    means: list[float], seed: int, draws: int
) -> tuple[float, float] | None:
    if len(means) < 2:
        return None
    rng = Random(seed)
    samples = sorted(fmean(rng.choices(means, k=len(means))) for _ in range(draws))
    return samples[draws // 40], samples[draws - draws // 40 - 1]


def family_success(rows: Sequence[Trial], *, seed: int) -> dict[str, object]:
    """Describe correctness with equal weights for distinct observed families."""
    groups: dict[str, list[bool]] = defaultdict(list)
    for row in rows:
        if row.expected_status == "solved" and row.correct is not None:
            groups[row.family].append(row.correct)
    means = [fmean(groups[name]) for name in sorted(groups)]
    return {
        "families": len(means),
        "family_macro_success": fmean(means) if means else None,
        "descriptive_interval95": _family_interval(means, seed, 2000),
    }


def contrasts(
    rows: Sequence[Trial], *, seed: int, draws: int = 2000
) -> list[dict[str, object]]:
    """Resample equal-weight family mean differences on common scorable pairs."""
    if draws < 100:
        raise ValueError("Use at least 100 bootstrap draws")
    by_mode: dict[str, dict[tuple[str, int], Trial]] = defaultdict(dict)
    for row in rows:
        identifier = row.id, row.repetition
        if identifier in by_mode[row.mode]:
            raise ValueError("Duplicate trial in paired evaluation")
        by_mode[row.mode][identifier] = row

    result = []
    for reference, treatment in combinations(sorted(by_mode), 2):
        old, new = by_mode[reference], by_mode[treatment]
        if old.keys() != new.keys():
            raise ValueError("Completed arms must contain identical paired trials")
        family_values: dict[str, list[int]] = defaultdict(list)
        wins = losses = excluded = 0
        for key in sorted(old):
            control, trial = old[key], new[key]
            if (control.family, control.expected_status) != (
                trial.family,
                trial.expected_status,
            ):
                raise ValueError("Paired trial annotations differ")
            if (
                trial.expected_status != "solved"
                or control.correct is None
                or trial.correct is None
            ):
                excluded += 1
                continue
            change = int(trial.correct) - int(control.correct)
            family_values[trial.family].append(change)
            wins += change == 1
            losses += change == -1

        means = [fmean(family_values[name]) for name in sorted(family_values)]
        comparison = Contrast(
            reference,
            treatment,
            len(old) - excluded,
            excluded,
            len(means),
            wins,
            losses,
            fmean(means) if means else None,
            _family_interval(means, seed, draws),
        )
        result.append(asdict(comparison))
    return result
