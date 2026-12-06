"""Independent closed-form and enumeration oracles for Moulinette families.

This module intentionally does not import ALEA's registry or mathematics code.
The generated answer is cross-checked here against standard formulas and
independent enumeration before it can enter a dataset.
"""

import math
from fractions import Fraction
from itertools import combinations
from statistics import NormalDist
from typing import Any, cast


def _bernstein(coefficients: tuple[Fraction, ...], t: Fraction) -> Fraction:
    degree = len(coefficients) - 1
    return sum(
        (
            value * math.comb(degree, index) * t**index * (1 - t) ** (degree - index)
            for index, value in enumerate(coefficients)
        ),
        Fraction(),
    )


def _density_integral(
    pieces: tuple[tuple[Any, ...], ...],
    lower: Fraction,
    upper: Fraction,
    order: int = 0,
    center: Fraction = Fraction(),
) -> Fraction:
    total = Fraction()
    for raw in pieces:
        start, end = Fraction(raw[0]), Fraction(raw[1])
        coefficients = tuple(Fraction(item) for item in raw[2:])
        width = end - start
        lo, hi = max(lower, start), min(upper, end)
        if hi <= lo:
            continue
        # Expand the Bernstein polynomial in powers of t and integrate each
        # monomial exactly after x = start + width*t.
        degree = len(coefficients) - 1
        a = start - center
        for i, coefficient in enumerate(coefficients):
            for j in range(degree - i + 1):
                bernstein_coefficient = (
                    coefficient
                    * math.comb(degree, i)
                    * math.comb(degree - i, j)
                    * (-1) ** j
                )
                power = i + j
                for q in range(order + 1):
                    x_coefficient = math.comb(order, q) * a ** (order - q) * width**q
                    lo_t, hi_t = (lo - start) / width, (hi - start) / width
                    total += (
                        width
                        * bernstein_coefficient
                        * x_coefficient
                        * (hi_t ** (power + q + 1) - lo_t ** (power + q + 1))
                        / (power + q + 1)
                    )
    return total


def calculate(name: str, a: dict[str, Any]) -> int | bool | Fraction | float:
    """Return a scalar reference result without calling an ALEA math tool."""
    f = Fraction
    if name == "count_product":
        result = math.prod(a["choices"])
    elif name == "ordered_with_replacement":
        result = a["n"] ** a["k"]
    elif name == "arrangement":
        result = math.perm(a["n"], a["k"])
    elif name == "factorial":
        result = math.factorial(a["n"])
    elif name == "permutation_with_repetition":
        counts = a["multiplicities"]
        result = math.factorial(sum(counts)) // math.prod(
            math.factorial(x) for x in counts
        )
    elif name == "combination":
        result = math.comb(a["n"], a["k"])
    elif name == "power_set_size":
        result = 2 ** a["n"]
    elif name == "stirling_approximation":
        n = a["n"]
        result = math.sqrt(2 * math.pi * n) * (n / math.e) ** n
    elif name == "uniform_probability":
        result = f(a["favorable"], a["total"])
    elif name == "complement_probability":
        result = 1 - f(a["p"])
    elif name in {
        "expectation",
        "variance",
        "standard_deviation",
        "discrete_moment",
        "discrete_centered_moment",
    }:
        law = tuple((f(x), f(p)) for x, p in a["distribution"])
        mean = sum((x * p for x, p in law), f())
        if name == "expectation":
            result = mean
        elif name == "variance":
            result = sum((p * (x - mean) ** 2 for x, p in law), f())
        elif name == "standard_deviation":
            var = sum((p * (x - mean) ** 2 for x, p in law), f())
            nr, dr = math.isqrt(var.numerator), math.isqrt(var.denominator)
            result = (
                f(nr, dr)
                if nr**2 == var.numerator and dr**2 == var.denominator
                else math.sqrt(float(var))
            )
        elif name == "discrete_moment":
            result = sum((p * x ** a["order"] for x, p in law), f())
        else:
            result = sum((p * (x - mean) ** a["order"] for x, p in law), f())
    elif name == "combination_with_repetition":
        result = math.comb(a["n"] + a["k"] - 1, a["k"])
    elif name == "multinomial_coefficient":
        counts = a["multiplicities"]
        result = math.factorial(sum(counts)) // math.prod(
            math.factorial(x) for x in counts
        )
    elif name == "union_probability":
        result = f(a["p_a"]) + f(a["p_b"]) - f(a["p_ab"])
    elif name == "inclusion_exclusion":
        result = sum((f(a[k]) for k in ("p_a", "p_b", "p_c", "p_abc")), f()) - sum(
            (f(a[k]) for k in ("p_ab", "p_ac", "p_bc")), f()
        )
    elif name == "conditional_probability":
        result = f(a["p_ab"]) / f(a["p_b"])
    elif name == "conditional_intersection":
        result = f(a["p_a_given_b"]) * f(a["p_b"])
    elif name == "independent_intersection":
        result = f(a["p_a"]) * f(a["p_b"])
    elif name == "is_independent":
        result = f(a["p_a"]) * f(a["p_b"]) == f(a["p_ab"])
    elif name in {"total_probability", "bayes"}:
        rows = tuple((f(prior), f(likelihood)) for prior, likelihood in a["partition"])
        evidence = sum((prior * likelihood for prior, likelihood in rows), f())
        result = (
            evidence
            if name == "total_probability"
            else rows[a["index"]][0] * rows[a["index"]][1] / evidence
        )
    elif name == "tree_path_probability":
        result = math.prod((f(x) for x in a["branches"]), start=f(1))
    elif name == "tree_event_probability":
        result = sum((f(x) for x in a["paths"]), f())
    elif name == "discrete_pmf":
        result = sum((f(p) for x, p in a["distribution"] if f(x) == f(a["x"])), f())
    elif name == "discrete_cdf":
        result = sum((f(p) for x, p in a["distribution"] if f(x) <= f(a["x"])), f())
    elif name == "discrete_interval":
        result = sum(
            (
                f(p)
                for x, p in a["distribution"]
                if (f(x) > a["lower"] or (a["include_lower"] and f(x) == a["lower"]))
                and (f(x) < a["upper"] or (a["include_upper"] and f(x) == a["upper"]))
            ),
            f(),
        )
    elif name == "bernoulli_pmf":
        result = f(a["p"]) if a["k"] == 1 else 1 - f(a["p"]) if a["k"] == 0 else f()
    elif name in {"binomial_pmf", "binomial_interval"}:
        n, p = int(a["n"]), f(a["p"])

        def binomial_mass(k: int) -> Fraction:
            return (
                f(math.comb(n, k)) * p**k * (1 - p) ** (n - k) if 0 <= k <= n else f()
            )

        result = (
            binomial_mass(int(a["k"]))
            if name == "binomial_pmf"
            else sum(
                (
                    binomial_mass(k)
                    for k in range(max(0, int(a["lower"])), min(n, int(a["upper"])) + 1)
                ),
                f(),
            )
        )
    elif name in {"geometric_pmf", "geometric_cdf"}:
        k, p = int(a["k"]), f(a["p"])
        result = (
            (1 - p) ** (k - 1) * p
            if name == "geometric_pmf" and k >= 1
            else f()
            if name == "geometric_pmf"
            else 1 - (1 - p) ** max(0, k)
        )
    elif name in {"hypergeometric_pmf", "hypergeometric_interval"}:
        n, s, draws = int(a["population"]), int(a["successes"]), int(a["draws"])

        def hypergeometric_mass(k: int) -> Fraction:
            return (
                f(math.comb(s, k) * math.comb(n - s, draws - k), math.comb(n, draws))
                if max(0, draws - (n - s)) <= k <= min(s, draws)
                else f()
            )

        result = (
            hypergeometric_mass(int(a["k"]))
            if name == "hypergeometric_pmf"
            else sum(
                (
                    hypergeometric_mass(k)
                    for k in range(int(a["lower"]), int(a["upper"]) + 1)
                ),
                f(),
            )
        )
    elif name in {"poisson_pmf", "poisson_interval", "poisson_cdf", "poisson_survival"}:
        rate = float(a["rate"])

        def poisson_mass(k: int) -> float:
            return math.exp(-rate) * rate**k / math.factorial(k) if k >= 0 else 0.0

        if name == "poisson_pmf":
            result = poisson_mass(int(a["k"]))
        elif name == "poisson_interval":
            result = math.fsum(
                poisson_mass(k)
                for k in range(max(0, int(a["lower"])), int(a["upper"]) + 1)
            )
        elif name == "poisson_cdf":
            result = math.fsum(poisson_mass(k) for k in range(max(0, int(a["k"])) + 1))
        else:
            cdf = math.fsum(poisson_mass(k) for k in range(max(0, int(a["k"])) + 1))
            result = 1.0 - cdf
    elif name in {
        "uniform_pdf",
        "uniform_cdf",
        "uniform_interval",
        "uniform_mean",
        "uniform_variance",
        "uniform_survival",
        "uniform_quantile",
    }:
        lo, hi = f(a.get("a", 0)), f(a.get("b", 1))
        if name == "uniform_pdf":
            result = 1 / (hi - lo) if lo <= a["x"] <= hi else f()
        elif name == "uniform_cdf":
            result = (min(hi, max(lo, f(a["x"]))) - lo) / (hi - lo)
        elif name == "uniform_interval":
            result = max(f(), min(f(a["upper"]), hi) - max(f(a["lower"]), lo)) / (
                hi - lo
            )
        elif name == "uniform_mean":
            result = (lo + hi) / 2
        elif name == "uniform_variance":
            result = (hi - lo) ** 2 / 12
        elif name == "uniform_survival":
            result = 1 - (min(hi, max(lo, f(a["x"]))) - lo) / (hi - lo)
        else:
            result = lo + (hi - lo) * f(a["p"])
    elif name in {
        "exponential_pdf",
        "exponential_cdf",
        "exponential_interval",
        "exponential_mean",
        "exponential_variance",
        "exponential_survival",
        "exponential_quantile",
    }:
        rate = float(a["rate"])
        if name == "exponential_pdf":
            result = rate * math.exp(-rate * a["x"]) if a["x"] >= 0 else 0.0
        elif name == "exponential_cdf":
            result = 1 - math.exp(-rate * a["x"]) if a["x"] > 0 else 0.0
        elif name == "exponential_interval":
            lo, hi = max(0, a["lower"]), max(0, a["upper"])
            result = math.exp(-rate * lo) - math.exp(-rate * hi)
        elif name == "exponential_mean":
            result = 1 / f(a["rate"])
        elif name == "exponential_variance":
            result = 1 / f(a["rate"]) ** 2
        elif name == "exponential_survival":
            result = math.exp(-rate * max(0, a["x"]))
        else:
            result = -math.log1p(-float(a["p"])) / rate
    elif name in {
        "normal_pdf",
        "normal_cdf",
        "normal_interval",
        "normal_mean",
        "normal_variance",
        "normal_survival",
        "normal_standardize",
        "normal_quantile",
    }:
        mu, sigma = float(a.get("mean", 0)), float(a.get("sigma", 1))
        normal_law = NormalDist(mu, sigma)
        if name == "normal_pdf":
            result = normal_law.pdf(float(a["x"]))
        elif name == "normal_cdf":
            result = normal_law.cdf(float(a["x"]))
        elif name == "normal_interval":
            result = normal_law.cdf(float(a["upper"])) - normal_law.cdf(
                float(a["lower"])
            )
        elif name == "normal_mean":
            result = f(a["mean"])
        elif name == "normal_variance":
            result = f(a["sigma"]) ** 2
        elif name == "normal_survival":
            result = 1 - normal_law.cdf(float(a["x"]))
        elif name == "normal_standardize":
            result = (f(a["x"]) - f(a["mean"])) / f(a["sigma"])
        else:
            result = normal_law.inv_cdf(float(a["p"]))
    elif name in {
        "density_normalization_constant",
        "piecewise_density_pdf",
        "piecewise_density_interval",
        "piecewise_density_cdf",
        "piecewise_density_moment",
    }:
        pieces = tuple(tuple(Fraction(x) for x in row) for row in a["pieces"])
        area = sum(
            (
                (Fraction(row[1]) - Fraction(row[0]))
                * sum(map(Fraction, row[2:]), f())
                / len(row[2:])
                for row in pieces
            ),
            f(),
        )
        if name == "density_normalization_constant":
            result = 1 / area
        elif name == "piecewise_density_pdf":
            row = next((p for p in pieces if p[0] <= a["x"] < p[1]), None)
            result = (
                f()
                if row is None
                else _bernstein(
                    tuple(map(Fraction, row[2:])),
                    (f(a["x"]) - row[0]) / (row[1] - row[0]),
                )
            )
        elif name in {"piecewise_density_interval", "piecewise_density_cdf"}:
            lo, hi = (
                (f(a["lower"]), f(a["upper"]))
                if name == "piecewise_density_interval"
                else (pieces[0][0], f(a["x"]))
            )
            result = _density_integral(pieces, lo, hi)
        else:
            order = a["order"]
            mean = (
                _density_integral(pieces, pieces[0][0], pieces[-1][1], 1)
                if a["centered"]
                else f()
            )
            result = _density_integral(pieces, pieces[0][0], pieces[-1][1], order, mean)
    elif name == "event_cardinality":
        result = len(set(a["event"]))
    elif name == "rooted_tree_event_probability":
        joint = [f(1)]
        for parent, mass in zip(a["parents"], a["conditional_masses"], strict=True):
            joint.append(joint[parent] * f(mass))
        result = sum((joint[index] for index in a["leaves"]), f())
    elif name == "finite_event_probability":
        result = sum((f(a["masses"][i]) for i in set(a["event"])), f())
    elif name in {"partition_event_probability", "partition_posterior"}:
        weights = tuple(
            sum((f(a["masses"][i]) for i in set(cell) & set(a["evidence"])), f())
            for cell in a["cells"]
        )
        result = (
            weights[a["index"]] / sum(weights, f())
            if name == "partition_posterior"
            else sum(weights, f())
        )
    elif name == "finite_event_independence":
        masses: tuple[Fraction, ...] = tuple(map(Fraction, a["masses"]))
        events = tuple(tuple(set(event)) for event in a["events"])
        probs = tuple(sum((masses[i] for i in event), f()) for event in events)
        result = True
        max_size = len(events) if a["mutual"] else 2
        for size in range(2, max_size + 1):
            for selection in combinations(range(len(events)), size):
                overlap = set(range(len(masses)))
                for j in selection:
                    overlap &= set(events[j])
                joint_mass = f()
                for index in overlap:
                    joint_mass += masses[index]
                if joint_mass != math.prod((probs[j] for j in selection), start=f(1)):
                    result = False
                    break
            if not result:
                break
    elif name == "binomial_evaluate":
        result = (f(a["a"]) + f(a["b"])) ** a["n"]
    else:
        raise KeyError(f"No independent Moulinette oracle for {name}")
    return cast(int | bool | Fraction | float, result)


def calculate_composite(name: str, a: dict[str, Any]) -> Fraction | float:
    """Independent references for the linked, multi-concept exercise families."""
    f = Fraction
    if name == "urn_conditional_red_green":
        red, blue, green, draws = (a[k] for k in ("red", "blue", "green", "draws"))
        denominator = sum(
            math.comb(red, r) * math.comb(blue, b) * math.comb(green, g)
            for r in range(min(red, draws) + 1)
            for b in range(min(blue, draws - r) + 1)
            for g in range(1, min(green, draws - r - b) + 1)
            if r + b + g == draws
        )
        numerator = sum(
            math.comb(red, r) * math.comb(blue, b) * math.comb(green, g)
            for r in range(2, min(red, draws) + 1)
            for b in range(min(blue, draws - r) + 1)
            for g in range(1, min(green, draws - r - b) + 1)
            if r + b + g == draws
        )
        return f(numerator, denominator)
    if name == "three_color_one_each":
        r, b, g = a["red"], a["blue"], a["green"]
        return f(r * b * g, math.comb(r + b + g, 3))
    if name == "bayes_total_two_sources":
        p, sensitivity, false_positive = map(
            f, (a["prior"], a["sensitivity"], a["false_positive"])
        )
        return p * sensitivity / (p * sensitivity + (1 - p) * false_positive)
    if name == "tree_event_two_branches":
        p, q1, q2 = map(
            f, (a["first_branch"], a["event_given_first"], a["event_given_other"])
        )
        return p * q1 + (1 - p) * q2
    if name == "discrete_moments_three_points":
        p = f(a["mass"])
        values = (0, 1, 2)
        masses = (p, p, 1 - 2 * p)
        mean = sum((x * m for x, m in zip(values, masses, strict=True)), f())
        return sum(
            (m * (x - mean) ** 2 for x, m in zip(values, masses, strict=True)), f()
        )
    if name == "affine_mean_variance":
        mean, variance, scale = map(f, (a["mean"], a["variance"], a["scale"]))
        return scale**2 * variance
    if name == "binomial_upper_tail":
        n, lower, p = a["trials"], a["lower"], f(a["success_probability"])
        return sum(
            (
                f(math.comb(n, k)) * p**k * (1 - p) ** (n - k)
                for k in range(lower, n + 1)
            ),
            f(),
        )
    if name == "hypergeometric_event_from_counts":
        n, successes, draws, k = (
            a[k] for k in ("population", "successes", "draws", "exact_successes")
        )
        return f(
            math.comb(successes, k) * math.comb(n - successes, draws - k),
            math.comb(n, draws),
        )
    if name == "poisson_nonzero_complement":
        return 1.0 - math.exp(-float(a["rate"]))
    if name == "normalized_linear_density_interval":
        # On [0,L], normalize the shape x by c=2/L^2; integrate [L/2,L].
        length = f(a["length"])
        normalizer = f(2, 1) / length**2
        return normalizer * (length**2 - (length / 2) ** 2) / 2
    if name == "exponential_memoryless":
        return math.exp(-float(f(a["rate"]) * f(a["additional_time"])))
    if name == "normal_standardize_then_cdf":
        z = float(f(a["value"] - a["mean"]) / f(a["sigma"]))
        return NormalDist().cdf(z)
    if name == "event_union_then_conditional":
        pa, pb, pab = map(f, (a["p_a"], a["p_b"], a["p_intersection"]))
        union = pa + pb - pab
        return pa / union
    if name == "multinomial_allocation_probability":
        counts = a["counts"]
        total = sum(counts)
        ways = math.factorial(total) // math.prod(math.factorial(n) for n in counts)
        return f(ways, len(counts) ** total)
    if name == "finite_event_union_probability":
        outcomes = set(a["event_a"]) | set(a["event_b"])
        return sum((f(a["masses"][index]) for index in outcomes), f())
    if name == "finite_event_complement_probability":
        outcomes = set(range(len(a["masses"]))) - set(a["event"])
        return sum((f(a["masses"][index]) for index in outcomes), f())
    raise KeyError(f"No independent composite oracle for {name}")
