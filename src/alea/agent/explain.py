"""Render mathematical derivations from checked operations and their operands."""

from decimal import Context, Decimal, localcontext
from fractions import Fraction

from alea.agent import Answer, Calculation
from alea.settings import Language


def _number(value: object, latex: bool) -> str:
    if isinstance(value, Fraction) and latex and value.denominator != 1:
        return rf"\frac{{{value.numerator}}}{{{value.denominator}}}"
    return str(value)


def _math(value: str, latex: bool) -> str:
    return rf"\({value}\)" if latex else value


def _value(row: Calculation, latex: bool) -> str:
    value = row.result
    if row.approximate_inputs and isinstance(value, (int, Fraction)):
        with localcontext(Context(prec=10)):
            number = Fraction(value)
            return str(Decimal(number.numerator) / Decimal(number.denominator))
    return _number(value, latex)


def _operation(
    row: Calculation, french: bool, latex: bool, *, terminal_step: bool
) -> str:
    """Explain a checked operation without using its implementation name as prose."""
    args = row.arguments or {}

    def n(key: str) -> str:
        return _number(args[key], latex)

    def ratio(a: str, b: str) -> str:
        return rf"\frac{{{a}}}{{{b}}}" if latex else f"({a})/({b})"

    def choose(a: str, b: str) -> str:
        return rf"\binom{{{a}}}{{{b}}}" if latex else f"C({a}, {b})"

    times = r"\times " if latex else " × "
    union, intersection = (r"\cup ", r"\cap ") if latex else (" ∪ ", " ∩ ")
    formula_adds_result = True
    if row.tool == "uniform_probability" and {"favorable", "total"} <= args.keys():
        text = (
            "Les issues étant supposées équiprobables, on rapporte le nombre "
            "d’issues favorables au nombre d’issues possibles."
            if french
            else "Under equiprobability, divide the number of favorable outcomes "
            "by the total number of outcomes."
        )
        formula = ("P(A)=" if terminal_step else "") + ratio(n("favorable"), n("total"))
        if args["favorable"] == args["total"]:
            text = (
                "Toutes les issues sont favorables. L’événement est certain."
                if french
                else "Every outcome is favorable, so the event is certain."
            )
            space = r"\Omega" if latex else "Ω"
            formula = ("P(A)=" if terminal_step else "") + f"P({space})"
        elif args["favorable"] == 0:
            text = (
                "Il n’y a aucune issue favorable. L’événement est impossible."
                if french
                else "There are no favorable outcomes, so the event is impossible."
            )
            empty = r"\varnothing" if latex else "∅"
            formula = ("P(A)=" if terminal_step else "") + f"P({empty})"
    elif row.tool == "combination" and {"n", "k"} <= args.keys():
        text = (
            "L’ordre ne compte pas. On utilise une combinaison."
            if french
            else "Order does not matter, so we use a combination."
        )
        formula = choose(n("n"), n("k"))
    elif (
        row.tool == "count_product"
        and isinstance(choices := args.get("choices"), tuple)
        and choices
    ):
        text = (
            "On multiplie les nombres de choix successifs."
            if french
            else "Multiply the number of choices at successive stages."
        )
        formula = times.join(_number(choice, latex) for choice in choices)
    elif row.tool == "union_probability" and {"p_a", "p_b", "p_ab"} <= args.keys():
        text = (
            "Pour « A ou B », on additionne les deux probabilités et "
            "on retranche leur intersection, comptée deux fois."
            if french
            else "For ‘A or B’, add both probabilities and subtract the overlap "
            "to avoid counting it twice."
        )
        if args["p_ab"] == 0:
            text += (
                " Ici, A et B sont incompatibles."
                if french
                else " Here A and B are disjoint."
            )
        formula = f"P(A{union}B)=P(A)+P(B)-P(A{intersection}B)=" + (
            f"{n('p_a')}+{n('p_b')}-{n('p_ab')}"
        )
    elif row.tool == "conditional_probability" and {"p_ab", "p_b"} <= args.keys():
        text = (
            "Soit A l’événement recherché et B la condition donnée. On rapporte "
            "la probabilité de l’intersection à celle de B, qui est positive."
            if french
            else "Let A be the event of interest and B the given condition. "
            "Divide the probability of the intersection by the "
            "positive probability of B."
        )
        formula = f"P(A|B)={ratio(f'P(A{intersection}B)', 'P(B)')}=" + ratio(
            n("p_ab"), n("p_b")
        )
    elif row.tool == "independent_intersection" and {"p_a", "p_b"} <= args.keys():
        text = (
            "Sous l’hypothèse d’indépendance, la probabilité de "
            "l’intersection est le produit des deux probabilités."
            if french
            else "Under independence, the probability of the intersection is "
            "the product of the two probabilities."
        )
        formula = f"P(A{intersection}B)={n('p_a')}{times}{n('p_b')}"
    elif (
        row.tool in {"add", "subtract", "multiply", "divide"}
        and {"a", "b"} <= args.keys()
    ):
        a, b = n("a"), n("b")
        formulas = {
            "add": f"{a}+({b})",
            "subtract": f"{a}-({b})",
            "multiply": f"{a}{times}({b})",
            "divide": ratio(a, b),
        }
        captions = {
            "add": ("On additionne les deux quantités.", "Add the two quantities."),
            "subtract": (
                "On retranche le second dénombrement ou terme du premier.",
                "Subtract the second count or term from the first.",
            ),
            "multiply": (
                "On prend le produit des deux quantités.",
                "Multiply the two quantities.",
            ),
            "divide": (
                "On divise le numérateur par le dénominateur non nul.",
                "Divide the numerator by the nonzero denominator.",
            ),
        }
        text = captions[row.tool][not french]
        formula = formulas[row.tool]
    elif row.tool == "complement_probability" and "p" in args:
        text = (
            "L’événement complémentaire rassemble les issues restantes."
            if french
            else "The complement contains all remaining outcomes."
        )
        formula = (r"P(A^\complement)" if latex else "P(Aᶜ)") + f"=1-{n('p')}"
    elif row.tool in {"expectation", "variance", "bayes"} and isinstance(
        rows := args.get("partition" if row.tool == "bayes" else "distribution"), tuple
    ):
        first = [f"({_number(a, latex)}){times}{_number(b, latex)}" for a, b in rows]
        weighted = "+".join(first)
        if row.tool == "expectation":
            text = (
                "On additionne les valeurs pondérées par leurs probabilités."
                if french
                else "Add the possible values weighted by their probabilities."
            )
            formula = "E[X]=" + weighted
        elif row.tool == "variance":
            text = (
                "On soustrait le carré de l’espérance au second moment."
                if french
                else "Subtract the square of the mean from the second moment."
            )
            squares = "+".join(
                f"({_number(a, latex)})^2{times}{_number(b, latex)}" for a, b in rows
            )
            variance = r"\operatorname{Var}(X)" if latex else "Var(X)"
            formula = f"{variance}=E[X^2]-E[X]^2=({squares})-({weighted})^2"
        else:
            text = (
                "On divise le poids de l’hypothèse retenue par la somme des poids "
                "obtenus par produit des probabilités a priori et des vraisemblances."
                if french
                else "Divide the selected hypothesis’s prior times likelihood "
                "by the sum of those weights over all hypotheses."
            )
            index = int(str(args["index"]))
            formula = f"P(H_{{{index + 1}}}|E)=" + ratio(first[index], weighted)
    elif row.tool == "arrangement" and {"n", "k"} <= args.keys():
        text = (
            "L’ordre compte et chaque objet ne peut être choisi qu’une fois."
            if french
            else "Order matters and each object can be chosen only once."
        )
        n_objects, k = n("n"), n("k")
        formula = f"A({n_objects},{k})=" + ratio(f"{n_objects}!", f"({n_objects}-{k})!")
    elif row.tool == "binomial_pmf" and {"n", "k", "p"} <= args.keys():
        text = (
            "Soit X le nombre de succès. Les essais sont indépendants et ont "
            "la même probabilité de succès, donc X suit une loi binomiale."
            if french
            else "Let X count successes. The trials are independent with a "
            "common success probability, so X has a binomial distribution."
        )
        trials, k, p = n("n"), n("k"), n("p")
        formula = f"P(X={k})"
        if 0 <= int(k) <= int(trials):
            formula += (
                "="
                + choose(trials, k)
                + (f"{times}({p})^{{{k}}}{times}(1-{p})^{{{trials}-{k}}}")
            )
    elif (
        row.tool == "hypergeometric_pmf"
        and {"population", "successes", "draws", "k"} <= args.keys()
    ):
        text = (
            "Soit X le nombre d’objets du type recherché. Dans un tirage uniforme "
            "sans remise, on compte les choix de chaque type puis tous les tirages."
            if french
            else "Let X count objects of the target type. Under uniform sampling "
            "without replacement, count the selections of each type and all draws."
        )
        population, successes, draws, observed = (
            int(n(key)) for key in ("population", "successes", "draws", "k")
        )
        formula = f"P(X={observed})"
        if (
            max(0, draws - (population - successes))
            <= observed
            <= min(draws, successes)
        ):
            favorable = (
                choose(str(successes), str(observed))
                + times
                + choose(str(population - successes), str(draws - observed))
            )
            formula += "=" + ratio(favorable, choose(str(population), str(draws)))
    elif (
        row.tool == "exponential_interval" and {"lower", "upper", "rate"} <= args.keys()
    ):
        text = (
            "Sur le support positif, la probabilité d’intervalle est la "
            "différence des probabilités de dépasser ses deux bornes."
            if french
            else "On the nonnegative support, subtract the survival "
            "probabilities at the two interval endpoints."
        )
        start = f"({n('lower')})" if Fraction(str(args["lower"])) >= 0 else "0"
        end = f"({n('upper')})" if Fraction(str(args["upper"])) >= 0 else "0"
        formula = (
            f"P({n('lower')}<X<{n('upper')})="
            f"e^{{-{n('rate')}{times}{start}}}-e^{{-{n('rate')}{times}{end}}}"
        )
    elif (
        row.tool == "normal_interval"
        and {"lower", "upper", "mean", "sigma"} <= args.keys()
    ):
        text = (
            "On centre et réduit les deux bornes, puis on soustrait les valeurs "
            "de la fonction de répartition normale standard."
            if french
            else "Standardize both endpoints, then subtract their normal CDF values."
        )
        phi = r"\Phi" if latex else "Φ"
        lower = ratio(f"{n('lower')}-({n('mean')})", n("sigma"))
        upper = ratio(f"{n('upper')}-({n('mean')})", n("sigma"))
        formula = f"{phi}({upper})-{phi}({lower})"
    else:
        labels = {
            "expectation": (
                "On pondère chaque valeur par sa probabilité et on somme.",
                "Multiply each value by its probability and sum.",
            ),
            "variance": (
                "On mesure la dispersion par les écarts au carré pondérés.",
                "Weight the squared deviations from the mean by their probabilities.",
            ),
            "bayes": (
                "On normalise les poids a priori multipliés par les vraisemblances.",
                "Normalize each prior weight multiplied by its likelihood.",
            ),
            "normal_interval": (
                "La probabilité d’intervalle est une différence de répartition.",
                "The interval probability is a difference of CDF values.",
            ),
            "complement_probability": (
                "On retranche la probabilité de l’événement de l’unité.",
                "Subtract the event probability from one.",
            ),
        }
        text = labels.get(
            row.tool,
            (
                "On applique la relation ci-dessous au modèle retenu.",
                "Apply the following relation to the stated model.",
            ),
        )[not french]
        formula = row.formula
        formula_adds_result = False
    value = _value(row, latex)
    if formula_adds_result:
        approximate = row.approximate_inputs or isinstance(row.result, float)
        sign = r"\approx " if latex and approximate else " ≈ " if approximate else " = "
        return f"{text}\n\n{_math(formula + sign + value, latex)}"
    return f"{text}\n\n{formula}\n\n{_math(value, latex)}"


def explanation(answer: Answer, language: Language, *, latex: bool = False) -> str:
    """Explain checked results; use the same derivation in web and terminal."""
    french = language == Language.FR
    verified = {
        row.step: row
        for row in answer.trace
        if row.verified and row.attempt == answer.attempts
    }
    if not answer.outcomes and answer.answer_ref not in verified:
        return answer.message or (
            "Aucun résultat validé." if french else "No verified result."
        )
    lines = []
    if answer.assumptions:
        title = "Hypothèses" if french else "Assumptions"
        lines.append(
            f"**{title}**\n\n" + "\n".join(f"- {a}" for a in answer.assumptions)
        )
    if answer.target and answer.target in answer.question:
        lines.append(
            ("On cherche " if french else "We want to determine ") + answer.target
        )
    targets = [(p.question, p.answer_ref, p.issue) for p in answer.outcomes] or [
        ("", answer.answer_ref, "")
    ]
    explained: set[str] = set()
    for index, (question, ref, issue) in enumerate(targets, 1):
        if question:
            lines.append(f"### {index}. {question}")
        if ref not in verified:
            lines.append(
                issue
                or (
                    "Le calcul n’a pas pu être validé pour cette question."
                    if french
                    else "The calculation could not be verified for this question."
                )
            )
            continue
        required, pending = set(), [ref]
        while pending:
            name = pending.pop()
            if name not in required:
                required.add(name)
                pending.extend(verified[name].references.values())
        for name, row in verified.items():
            if name in required and name not in explained:
                lines.append(_operation(row, french, latex, terminal_step=name == ref))
                explained.add(name)
        row = verified[ref]
        value = row.result
        title = "Conclusion"
        approximate = isinstance(value, float) or row.approximate_inputs
        if approximate:
            lead = "on obtient environ" if french else "the result is approximately"
        elif row.result_kind == "probability":
            lead = (
                "la probabilité cherchée vaut"
                if french
                else "the requested probability is"
            )
        else:
            lead = "le résultat exact est" if french else "the exact result is"
        conclusion = f"**{title}** — {lead} {_math(_value(row, latex), latex)}"
        if ref == answer.answer_ref and answer.unit:
            conclusion += f" {answer.unit}"
        if isinstance(value, Fraction) and value.denominator != 1 and not approximate:
            with localcontext(Context(prec=6)):
                decimal = Decimal(value.numerator) / Decimal(value.denominator)
                number = str(decimal).replace(".", ",") if french else str(decimal)
            conclusion += f" (≈ {number})"
        lines.append(conclusion + ".")
    if not latex:
        return "\n\n".join(lines).replace("**", "").replace("### ", "")
    return "\n\n".join(lines)


def answer_summary(answer: Answer) -> str:
    """Carry checked conclusions, rather than execution traces, into follow-ups."""
    if not answer.outcomes:
        return str(answer.result) if answer.result is not None else answer.message
    results = {
        row.step: _value(row, False)
        for row in answer.trace
        if row.verified and row.attempt == answer.attempts
    }
    return " · ".join(
        f"{number}: {results[part.answer_ref]}"
        for number, part in enumerate(answer.outcomes, 1)
        if part.answer_ref in results
    )
