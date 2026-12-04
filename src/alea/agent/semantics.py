"""Deterministic checks against declared premises and known tool quantities."""

from dataclasses import dataclass

from alea.registry import Tool


class SemanticError(ValueError):
    """A typed plan declares a premise incompatible with its chosen operations."""


# Each value is a closed vocabulary for a model assertion, never prose.
CONDITIONS = {
    "sampling": ("without_replacement", "independent_trials"),
    "independence": ("independent", "dependent"),
    "trial_probabilities": ("identical", "varying"),
    "geometric_counts": ("trials", "failures"),
    "rate_parameter": ("rate", "scale"),
    "normal_spread": ("standard_deviation", "variance"),
    "event_bound": ("at_most", "greater_than", "closed_interval", "point_mass"),
    "result_kind": ("probability", "density", "distribution", "count", "set", "moment"),
}


@dataclass(frozen=True)
class Condition:
    step: str
    premise: str
    value: str


def result_role(tool: Tool) -> str:
    """Known meaning of a tool result, if its metadata or contract establishes it."""
    if tool.id.endswith("_variance") or tool.id == "variance":
        return "variance"
    if tool.id == "standard_deviation":
        return "standard_deviation"
    if tool.id == "exponential_mean":
        return "scale"
    if tool.id.endswith("_quantile"):
        return "threshold"
    if tool.id.endswith("_mean") or tool.id in {"expectation", "discrete_moment"}:
        return "moment"
    if (
        tool.result_kind == "value"
        and tool.return_type is int
        and any(identifier.startswith("COMB-") for identifier in tool.source_ids)
    ):
        return "count"
    return tool.result_kind


def _expected(tool: Tool, premise: str) -> str | None:
    name = tool.id
    trial_law = name.startswith(("binomial_pmf", "binomial_interval", "geometric_"))
    if premise == "sampling":
        if name.startswith("hypergeometric_"):
            return "without_replacement"
        if trial_law:
            return "independent_trials"
    if premise == "independence" and (trial_law or name == "independent_intersection"):
        return "independent"
    if premise == "trial_probabilities" and trial_law:
        return "identical"
    if premise == "geometric_counts" and name.startswith("geometric_"):
        return "trials"
    if premise == "rate_parameter" and "rate" in tool.parameter_schema:
        if name.startswith(("poisson_", "exponential_")):
            return "rate"
    if premise == "normal_spread" and name.startswith("normal_"):
        return "standard_deviation"
    if premise == "event_bound" and tool.result_kind == "probability":
        for suffix, bound in (
            ("_cdf", "at_most"),
            ("_survival", "greater_than"),
            ("_interval", "closed_interval"),
            ("_pmf", "point_mass"),
        ):
            # The finite discrete tool states actual inclusion in its arguments.
            if name.endswith(suffix) and name != "discrete_interval":
                return bound
    if premise == "result_kind":
        role = result_role(tool)
        if role in {"variance", "standard_deviation", "scale"}:
            return "moment"
        return role
    return None


def check_condition(condition: Condition, tool: Tool) -> None:
    required = _expected(tool, condition.premise)
    if required != condition.value:
        expectation = required or "no supported check for this operation"
        raise SemanticError(
            f"{condition.step}: {condition.premise}={condition.value} "
            f"conflicts with {tool.id} ({expectation})"
        )


def check_reference_role(producer: Tool, consumer: Tool, path: tuple[str, ...]) -> None:
    """Reject documented quantity mismatches on direct argument bindings."""
    if len(path) != 1:
        return
    argument = path[0]
    role = result_role(producer)
    if argument in {
        "p",
        "p_a",
        "p_b",
        "p_ab",
        "p_c",
        "p_ac",
        "p_bc",
        "p_abc",
        "p_a_given_b",
    } and role in {
        "density",
        "variance",
        "standard_deviation",
        "scale",
        "threshold",
        "count",
    }:
        raise SemanticError(
            f"{consumer.id}.{argument} expects a probability, received {role}"
        )
    if consumer.id.startswith("normal_") and argument == "sigma" and role == "variance":
        raise SemanticError(
            f"{consumer.id}.sigma expects standard deviation, received variance"
        )
    if consumer.id.startswith(("exponential_", "poisson_")) and argument == "rate":
        if role == "scale":
            raise SemanticError(f"{consumer.id}.rate expects a rate, received scale")
