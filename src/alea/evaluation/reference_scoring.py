"""Score only reference targets with an independently annotated scalar value."""

import math

from alea.evaluation.reference import ReferenceKey
from alea.evaluation.scoring import number
from alea.solution import Exceptional, Expression, Quantity, magnitude


def score_reference(
    status: str, result: object, key: ReferenceKey
) -> tuple[bool | None, str | None]:
    """Return numeric agreement, or an explicit reason for manual review/exclusion."""
    if key.exclusion is not None:
        return None, key.exclusion
    if status != "solved":
        return False, None
    try:
        if isinstance(result, Quantity):
            if isinstance(result.value, (Expression, Exceptional)):
                return None, "result_requires_review"
            actual = magnitude(result.value)
        else:
            actual = number(repr(result) if type(result) is float else result)
    except (ValueError, OverflowError):
        return None, "result_requires_review"
    if key.exact is not None:
        return actual == key.exact, None
    assert key.tolerance is not None and key.approximate is not None
    abs_tol, rel_tol = key.tolerance
    try:
        return math.isclose(
            float(actual), key.approximate, abs_tol=abs_tol, rel_tol=rel_tol
        ), None
    except OverflowError:
        return False, None
