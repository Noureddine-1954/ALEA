"""Shared conversational entry point. Scientific runs call the solver directly."""

import hashlib
import re
import unicodedata
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from fractions import Fraction
from itertools import combinations, permutations, product

from alea.agent import Answer, Citation, solve
from alea.agent.provider import Provider
from alea.conversation import Turn, bounded_history, followup_history
from alea.mathematics.validation import MathLimitError
from alea.registry import TOOL_REGISTRY, Tool
from alea.retrieval.corpus import load_corpus
from alea.settings import Language, Settings

IDENTITY = (
    "ALEA est un assistant pédagogique spécialisé en probabilités et en analyse "
    "combinatoire. Il combine la compréhension du langage naturel, les ressources "
    "du cours et un moteur de calcul mathématique vérifiable."
)
IDENTITY_EN = (
    "ALEA is a teaching assistant for probability and combinatorics. It combines "
    "natural-language understanding, course resources and a verifiable "
    "mathematical engine."
)
CAPABILITIES = (
    "Je peux expliquer le cours, vérifier un calcul et proposer des exercices "
    "guidés en dénombrement, probabilités, lois discrètes et lois continues. "
    "Pour un problème ambigu, je demande les hypothèses manquantes. "
    "Les lois jointes et la covariance sont hors du programme pris en charge.",
    "I can explain the course, check calculations and guide practice in counting, "
    "probability, discrete laws and continuous laws. I ask for missing assumptions "
    "when they matter. Joint distributions and covariance are outside my scope.",
)
TOPICS = {
    "counting": (
        r"combinatoire|combinaisons?|denombrement|combinatorics|"
        r"combinations?|counting"
    ),
    "binomial": r"binomial(?:e)?",
    "conditional": r"(?:probabilite )?conditionnel(?:le)?|conditional(?: probability)?",
    "random_variable": r"variables? aleatoires?(?: discretes?)?|random variables?",
    "uniform": r"(?:loi )?uniforme|uniform distribution",
    "density": r"densites?|density|densities|continu(?:ous|es?)",
    "probability": r"probabilites?|probability|events?|evenements?",
    "discrete": r"discret(?:e|es)?",
}
LESSONS = {
    "counting": (
        "COMB-COMBINATION-001",
        r"Une combinaison choisit un groupe sans tenir compte de l’ordre. "
        r"Pour choisir \(k\) objets parmi \(n\) objets distincts sans remise, "
        r"on divise le nombre de listes ordonnées par les \(k!\) ordres "
        r"de chaque groupe. "
        r"On obtient \(\binom nk=n!/[k!(n-k)!]\).",
        r"A combination chooses a group without regard to order. For \(k\) of \(n\) "
        r"distinct items without replacement, divide the ordered count by "
        r"the \(k!\) orders of each group. This gives \(\binom nk=n!/[k!(n-k)!]\).",
    ),
    "probability": (
        "PROB-SPACE-001",
        r"L’univers \(\Omega\) contient les issues possibles. Un événement "
        r"\(A\) est un sous-ensemble de cet univers. Sa probabilité mesure "
        r"la masse des issues qui le réalisent. On utilise \(|A|/|\Omega|\) "
        r"seulement si l’univers est fini et les issues équiprobables.",
        r"The sample space \(\Omega\) contains all possible outcomes. An event "
        r"\(A\) is a subset. Its probability is the mass of its outcomes. "
        r"Use \(|A|/|\Omega|\) for a finite space of equally likely outcomes.",
    ),
    "conditional": (
        "COND-CONDITIONAL-001",
        r"Conditionner par \(B\) revient à se restreindre aux issues où \(B\) "
        r"se produit. Si \(P(B)>0\), alors \(P(A\mid B)=P(A\cap B)/P(B)\). "
        r"Le dénominateur remet à l’échelle la masse restante.",
        r"Conditioning on \(B\) restricts attention to outcomes where \(B\) "
        r"occurs. If \(P(B)>0\), then \(P(A\mid B)=P(A\cap B)/P(B)\). "
        r"The denominator rescales the remaining mass.",
    ),
    "random_variable": (
        "RV-LAW-001",
        r"Une variable aléatoire \(X\) associe une valeur numérique à chaque "
        r"issue de \(\Omega\). Son image contient les valeurs que \(X\) peut prendre. "
        r"Pour un lancer de pièce, les issues sont pile et face. L’indicateur de pile "
        r"vaut \(1\) sur pile et \(0\) sur face. Des issues différentes peuvent "
        r"aussi donner la même valeur, par exemple pour l’indicateur d’un dé pair.",
        r"A random variable \(X\) assigns a number to each outcome in \(\Omega\). "
        r"Its range contains the values it can take. For a coin toss, the outcomes "
        r"are heads and tails. The heads indicator is \(1\) on heads and \(0\) "
        r"on tails. Different outcomes can also have the same value.",
    ),
    "discrete": (
        "RV-PMF-001",
        r"Une variable discrète prend un nombre fini ou dénombrable de valeurs. "
        r"Sa loi associe à chaque valeur \(x\) une masse \(P(X=x)\). "
        r"Ces masses sont positives ou nulles et leur somme vaut \(1\).",
        r"A discrete random variable has finitely or countably many possible values. "
        r"Its law assigns each value \(x\) a mass \(P(X=x)\). "
        r"The masses are nonnegative and sum to \(1\).",
    ),
    "binomial": (
        "DIST-BINOMIAL-001",
        r"La loi binomiale décrit le nombre \(X\) de succès dans \(n\) essais "
        r"indépendants, chacun de probabilité de succès \(p\). "
        r"Pour \(0\le k\le n\), \(P(X=k)=\binom nk p^k(1-p)^{n-k}\). "
        r"Le coefficient compte les placements possibles des succès.",
        r"The binomial law counts successes \(X\) in \(n\) independent trials "
        r"with the same success probability \(p\). For \(0\le k\le n\), "
        r"\(P(X=k)=\binom nk p^k(1-p)^{n-k}\). The coefficient counts "
        r"the possible positions of the successes.",
    ),
    "density": (
        "RV-CONTINUOUS-DENSITY-001",
        r"Une densité \(f\) est non négative et son intégrale totale vaut \(1\). "
        r"La masse d’un intervalle est \(P(a\le X\le b)=\int_a^b f(x)\,dx\). "
        r"La hauteur \(f(x)\) n’est pas une masse et \(P(X=x)=0\).",
        r"A density \(f\) is nonnegative and integrates to \(1\). "
        r"The interval mass is \(P(a\le X\le b)=\int_a^b f(x)\,dx\). "
        r"The height \(f(x)\) is not a probability mass and \(P(X=x)=0\).",
    ),
    "uniform": (
        "DIST-UNIFORM-INTERVAL-001",
        r"Sur \([a,b]\) avec \(a<b\), la loi uniforme a une densité "
        r"constante \(1/(b-a)\). La probabilité d’un sous-intervalle est "
        r"sa longueur divisée par \(b-a\).",
        r"On \([a,b]\) with \(a<b\), the uniform law has constant density "
        r"\(1/(b-a)\). The probability of a subinterval is its length divided "
        r"by \(b-a\).",
    ),
}


def normalized(text: str) -> str:
    plain = "".join(
        char
        for char in unicodedata.normalize("NFD", text.casefold())
        if not unicodedata.combining(char)
    )
    return " ".join(plain.replace("’", "'").split()).strip(" .!?…")


def topic(text: str) -> str | None:
    # Prefer specific laws to generic chapter names.
    for name in (
        "binomial",
        "conditional",
        "uniform",
        "counting",
        "density",
        "discrete",
        "random_variable",
        "probability",
    ):
        if re.search(rf"\b(?:{TOPICS[name]})\b", text):
            return name
    return None


_REQUEST = (
    r"(?:donne(?:-moi|z-moi)?|propose(?:-moi|z-moi)?|"
    r"genere(?:-moi)?|give(?: me)?|generate)"
)
_PRACTICE = re.compile(
    rf"(?:{_REQUEST}\s+)?(?:un |an? )?(?:(?:easy|intermediate|advanced|hard) )?"
    r"(?:(?:binomial|combinatorics|probability|discrete) )?"
    r"(?:exercice|exercise|practice problem)"
    r"(?:\s+(?:similaire|similar|facile|moyen|intermediaire|avance|difficile|"
    r"easy|intermediate|advanced|hard|sans correction|"
    r"without (?:the )?(?:solution|answer)|"
    r"(?:sur|de|on|about)\s+[^?!]+))*"
)
_EXAMPLE = re.compile(
    rf"(?:{_REQUEST}\s+)?(?:un |an? )?(?:exemple|example|worked example)"
    r"(?:\s+(?:similaire|similar|(?:sur|de|on|of|about)\s+[^?!]+))?"
)
_HINT = re.compile(
    rf"(?:{_REQUEST}\s+)?(?:(?:un |an? )?(?:autre |another )?)?(?:indice|hint)"
    r"(?: (?:supplementaire|de plus|s'il te plait|please))?"
)
_CORRECTION = re.compile(
    rf"(?:{_REQUEST}\s+)?(?:la |the )?(?:correction|solution|corrige)"
    r"(?: complet[e]?| complete)?"
)
_OWN_ANSWER = re.compile(
    r"(?:j'ai trouve|je trouve|ma reponse(?: est)?|i got|i found|my answer(?: is)?|"
    r"verifie(?: ma reponse)?|check(?: my answer)?)\s*[:=]?\s*"
    r"([+-]?\d{1,24}(?:\s*/\s*\d{1,24}|[.,]\d{1,24})?)(\s*%)?"
)


@dataclass(frozen=True)
class Practice:
    tool: str
    args: dict[str, object]
    prompt: tuple[str, str]
    hint: tuple[str, str]
    method: str


def practice(topic_name: str, request: str) -> Practice:
    """Generate bilingual development cases with independently checkable keys."""
    seed = hashlib.sha256(request.encode()).digest()[0] % 5
    n = 6 + seed
    hard = bool(re.search(r"\b(avance|difficile|advanced|hard)\b", request))
    mid = bool(re.search(r"\b(moyen|intermediaire|intermediate)\b", request))
    k = 4 if hard else 3 if mid else 2
    if topic_name == "counting":
        if hard:
            return Practice(
                "arrangement",
                {"n": n, "k": k},
                (
                    f"Parmi {n} personnes, combien de classements distincts des "
                    f"{k} premières places sont possibles, sans ex æquo ?",
                    f"Among {n} people, how many ordered top-{k} rankings are "
                    "possible without ties?",
                ),
                ("L’ordre des personnes compte.", "Order matters."),
                " × ".join(str(n - i) for i in range(k)),
            )
        return Practice(
            "combination",
            {"n": n, "k": k},
            (
                f"Combien de groupes de {k} objets peut-on former "
                f"parmi {n} objets distincts ?",
                f"How many groups of {k} objects can be chosen "
                f"from {n} distinct objects?",
            ),
            (
                "Un groupe ne change pas si on permute ses membres.",
                "Permuting a group’s members leaves the same group.",
            ),
            f"C({n}, {k})",
        )
    if topic_name in {"conditional", "probability"}:
        if topic_name == "conditional" or hard:
            return Practice(
                "conditional_probability",
                {"p_ab": Fraction(k, n), "p_b": Fraction(n - 1, n)},
                (
                    f"On choisit uniformément un entier de 1 à {n}. Sachant qu’il "
                    f"est inférieur à {n}, quelle est la probabilité "
                    f"qu’il soit au plus {k} ?",
                    f"Choose an integer uniformly from 1 to {n}. Given it is less than "
                    f"{n}, what is the probability it is at most {k}?",
                ),
                (
                    "Réduis l’univers aux entiers strictement inférieurs à la borne.",
                    "Restrict the sample space to integers strictly below the bound.",
                ),
                f"({k}/{n}) / ({n - 1}/{n})",
            )
        return Practice(
            "uniform_probability",
            {"favorable": k, "total": n},
            (
                f"On choisit uniformément un entier de 1 à {n}. Quelle est la "
                f"probabilité qu’il soit au plus {k} ?",
                f"Choose an integer uniformly from 1 to {n}. What is the "
                f"probability it is at most {k}?",
            ),
            (
                "Compte les entiers qui satisfont la condition.",
                "Count the integers meeting the condition.",
            ),
            f"{k}/{n}",
        )
    if topic_name in {"density", "uniform"}:
        if hard and topic_name == "density":
            return Practice(
                "uniform_variance",
                {"a": 0, "b": n},
                (
                    f"X suit la loi uniforme sur [0, {n}]. Calcule sa variance.",
                    f"X is uniform on [0, {n}]. Find its variance.",
                ),
                (
                    "Pars du second moment et retire le carré de l’espérance.",
                    "Start with the second moment and subtract the squared mean.",
                ),
                f"({n} − 0)² / 12",
            )
        return Practice(
            "uniform_interval",
            {"a": 0, "b": n, "lower": 1, "upper": k},
            (
                f"X suit la loi uniforme sur [0, {n}]. Calcule P(1 ≤ X ≤ {k}).",
                f"X is uniform on [0, {n}]. Compute P(1 ≤ X ≤ {k}).",
            ),
            (
                "Compare les longueurs de l’intervalle et du support.",
                "Compare the length of the interval with the length of the support.",
            ),
            f"({k} − 1) / {n}",
        )
    return _binomial(n, k, Fraction(1, 3 if hard else 2))


def _binomial(trials: int, k: int, p: Fraction) -> Practice:
    return Practice(
        "binomial_pmf",
        {"n": trials, "k": k, "p": p},
        (
            f"On répète {trials} essais indépendants, chacun de probabilité de "
            f"succès {p}. Quelle est la probabilité d’exactement {k} succès ?",
            f"Repeat {trials} independent trials, each with success probability "
            f"{p}. What is the probability of exactly {k} successes?",
        ),
        (
            "Choisis d’abord les positions des succès parmi les essais.",
            "First choose which positions among the trials are successes.",
        ),
        f"C({trials}, {k}) × ({p})^{k} × ({1 - p})^{trials - k}",
    )


def practice_key(case: Practice) -> Fraction:
    """Independent reference calculations for authored tutor templates."""
    a = case.args
    if case.tool in {"combination", "arrangement", "binomial_pmf"}:
        n, k = a["n"], a["k"]
        assert type(n) is int and type(k) is int
        if case.tool == "arrangement":
            return Fraction(sum(1 for _ in permutations(range(n), k)))
        if case.tool == "combination":
            return Fraction(sum(1 for _ in combinations(range(n), k)))
        p = a["p"]
        assert isinstance(p, Fraction)
        # Convolve independent Bernoulli masses, truncating above the target k.
        masses = [Fraction(1), *[Fraction(0)] * k]
        for _ in range(n):
            masses = [masses[0] * (1 - p)] + [
                masses[j] * (1 - p) + masses[j - 1] * p for j in range(1, k + 1)
            ]
        return masses[k]
    if case.tool == "uniform_probability":
        favorable, total = a["favorable"], a["total"]
        assert type(favorable) is int and type(total) is int
        return Fraction(sum(i <= favorable for i in range(1, total + 1)), total)
    if case.tool == "conditional_probability":
        joint, given = a["p_ab"], a["p_b"]
        assert isinstance(joint, Fraction) and isinstance(given, Fraction)
        return joint / given
    left, right = a["a"], a["b"]
    assert type(left) is int and type(right) is int
    if case.tool == "uniform_interval":
        lower, upper = a["lower"], a["upper"]
        assert type(lower) is int and type(upper) is int
        return Fraction(len(range(max(left, lower), min(right, upper))), right - left)
    if case.tool == "uniform_variance":
        mean = Fraction(left + right, 2)
        second_moment = Fraction(right**3 - left**3, 3 * (right - left))
        return second_moment - mean**2
    raise ValueError("Unknown practice reference")


def wants_graph(question: str) -> bool:
    return bool(
        re.match(
            r"^(?:trace|dessine|affiche|plot|graph|draw|show)\b.*"
            r"\b(?:courbe|graphique|densite|repartition|distribution|"
            r"density|cdf|pmf|plot)\b",
            normalized(question),
        )
    )


def _lesson_topic(text: str) -> str | None:
    request = re.fullmatch(
        r"(?:explique(?:-moi|z-moi)?|definis|qu'est-ce (?:que |qu')|c'est quoi |"
        r"que signifie|explain|define|what (?:is|are))\s*"
        r"(?:(?:l[ae]|une?|les|des|the|an?) |l')?(?:la loi |loi )?(.+)",
        text,
    )
    if request:
        name = request[1]
        for key, pattern in TOPICS.items():
            if re.fullmatch(pattern, name):
                return key
    return None


def _binomial_trial_change(text: str) -> int | None:
    match = re.fullmatch(
        r"(?:et si on repete l'experience|what if we repeat (?:the experiment|it)) "
        r"(\d{1,3}) (?:fois|times)",
        text,
    )
    return int(match[1]) if match else None


def _changed_example(previous: Practice, trials: int) -> Practice | None:
    if previous.tool != "binomial_pmf":
        return None
    k, p = previous.args["k"], previous.args["p"]
    if type(k) is not int or not isinstance(p, Fraction) or trials < k:
        return None
    return _binomial(trials, k, p)


def tutor_reply(
    question: str,
    settings: Settings,
    turns: tuple[Turn, ...] = (),
    *,
    registry: Mapping[str, Tool] = TOOL_REGISTRY,
    provider: Provider | None = None,
    include_knowledge: bool = True,
    excluded_sources: tuple[str, ...] = (),
    policy: str = "verified",
    balanced: bool = False,
    progress: Callable[[str], None] | None = None,
) -> Answer:
    """Answer safe teaching intents locally and use one checked planner otherwise."""
    text = normalized(question)
    english = settings.app.language == Language.EN
    turns = bounded_history(turns)
    own_answer = _OWN_ANSWER.fullmatch(text)
    requested_hint = _HINT.fullmatch(text)
    correction = _CORRECTION.fullmatch(text)
    example = _EXAMPLE.fullmatch(text)
    generated = _PRACTICE.fullmatch(text)
    why = re.fullmatch(r"pourquoi cette formule|why this formula", text)
    alternative = re.fullmatch(
        r"(?:une )?autre methode|(?:an? )?alternative (?:method|solution)|"
        r"is there another way",
        text,
    )
    simpler = re.fullmatch(
        r"(?:explique(?:-moi)? plus simplement|plus simplement|plus de details|"
        r"more detail|explain more simply|simpler explanation)",
        text,
    )

    def reply(
        message: str, source: Citation | None = None, *, clarify: bool = False
    ) -> Answer:
        return Answer(
            "needs_clarification" if clarify else "solved",
            "tutor",
            question,
            message=message,
            direct=not clarify,
            direct_sources=(source,) if source else (),
            language="en" if english else "fr",
            knowledge_enabled=include_knowledge,
        )

    if re.fullmatch(r"(?:bonjour|salut|bonsoir|hello|hi|hey)(?: alea)?", text):
        return reply(
            "Hello! What probability topic would you like to work on?"
            if english
            else "Bonjour ! Quel sujet de probabilités veux-tu travailler ?"
        )
    if re.fullmatch(
        r"qui es-tu|qui etes-vous|presente-toi|who are you|what is alea|"
        r"c'est quoi alea|introduce yourself",
        text,
    ):
        return reply(IDENTITY_EN if english else IDENTITY)
    if re.fullmatch(
        r"quelles sont tes (?:capacites|limites)|que (?:peux-tu|sais-tu) faire|"
        r"what can you do|what are your (?:capabilities|limitations)|"
        r"tu peux m'aider comment",
        text,
    ):
        return reply(CAPABILITIES[english])

    active_topic = None
    active: Practice | None = None
    hints = 0
    worked: Practice | None = None
    for turn in turns:
        previous = normalized(turn.question)
        if _PRACTICE.fullmatch(previous):
            saved_topic = turn.state.removeprefix("practice:")
            if turn.state.startswith("practice:") and saved_topic in LESSONS:
                active_topic = saved_topic
                restored_case = practice(active_topic, previous)
                active = restored_case if turn.summary in restored_case.prompt else None
            else:
                active_topic = None
                active = None
            hints = 0
            worked = None
        elif _EXAMPLE.fullmatch(previous):
            active_topic = topic(previous) or active_topic or "probability"
            worked = practice(active_topic, previous)
            active = None
        elif (change := _binomial_trial_change(previous)) is not None and worked:
            worked = _changed_example(worked, change)
        elif _HINT.fullmatch(previous):
            hints += 1
        elif (
            _OWN_ANSWER.fullmatch(previous)
            or _CORRECTION.fullmatch(previous)
            or previous
            in {
                "pourquoi cette formule",
                "why this formula",
                "une autre methode",
                "alternative method",
                "plus simplement",
                "plus de details",
            }
        ):
            continue
        else:
            active_topic = topic(previous)
            active = None
            worked = None
            hints = 0

    # A numerical follow-up is resolved locally only for our own known template.
    changed_trials = _binomial_trial_change(text)
    named_topic = topic(text)
    selected = named_topic or active_topic or "probability"
    candidate = None
    specific_topic = bool(re.search(r"\b(sur|about|of|on)\b|\bde l[ae]\b", text))
    if (generated or example) and (named_topic or not specific_topic):
        candidate = practice(selected, text)
    elif changed_trials is not None and worked is not None:
        candidate = _changed_example(worked, changed_trials)
    elif requested_hint or correction or own_answer or why or alternative:
        candidate = active or worked
        if candidate is None and (requested_hint or correction):
            return reply(
                "Which exercise would you like to work on?"
                if english
                else "Sur quel exercice veux-tu travailler ?",
                clarify=True,
            )
    if (
        candidate
        and (why or alternative)
        and (
            candidate.tool != "binomial_pmf"
            or (
                alternative
                and not (isinstance(n := candidate.args.get("n"), int) and n <= 12)
            )
        )
    ):
        candidate = None
    if (
        candidate is not None
        and registry.get(candidate.tool) is TOOL_REGISTRY[candidate.tool]
    ):
        if requested_hint:
            formula = registry[candidate.tool].formula
            return reply(
                (
                    f"Use this general formula: {formula}."
                    if english
                    else f"Utilise la formule générale : {formula}."
                )
                if hints
                else candidate.hint[english]
            )
        try:
            actual = registry[candidate.tool].call(candidate.args, limits=settings.math)
            expected = practice_key(candidate)
            if actual != expected:
                return Answer(
                    "internal_error", "tutor", question, "Practice check failed."
                )
        except (MathLimitError, TypeError, ValueError, ArithmeticError):
            return Answer(
                "resource_limit", "tutor", question, "Practice calculation unavailable."
            )
        if generated:
            answer = reply(candidate.prompt[english])
            answer.tutor_state = f"practice:{selected}"
            return answer
        if why and candidate.tool == "binomial_pmf":
            return reply(
                "Every pattern with the same number of successes has the same "
                "probability by independence. Add the masses of these disjoint "
                "patterns. The binomial coefficient counts their positions."
                if english
                else "Par indépendance, chaque ordre fixé des succès et échecs a "
                "la même probabilité. Les ordres sont disjoints, donc on "
                "additionne leurs probabilités. Le coefficient binomial "
                "compte les positions possibles des succès."
            )
        if alternative and candidate.tool == "binomial_pmf":
            n, k, p = (candidate.args[key] for key in ("n", "k", "p"))
            if (
                type(n) is int
                and n <= 12
                and type(k) is int
                and isinstance(p, Fraction)
            ):
                count = sum(
                    sum(outcomes) == k for outcomes in product((0, 1), repeat=n)
                )
                mass = p**k * (1 - p) ** (n - k)
                if count * mass == actual:
                    return reply(
                        f"Enumerate the binary strings of length {n}. "
                        f"{count} have exactly {k} ones, each of mass {mass}. "
                        f"Their total mass is **{actual}**."
                        if english
                        else f"Énumère les suites binaires de longueur {n}. "
                        f"{count} contiennent exactement {k} succès, chacune "
                        f"de masse {mass}. Leur masse totale vaut **{actual}**."
                    )
        derivation = f"{candidate.hint[english]}\n\n{candidate.method} = **{actual}**."
        if own_answer:
            try:
                proposed = Fraction(own_answer[1].replace(",", ".").replace(" ", ""))
                if own_answer[2]:
                    proposed /= 100
            except (ValueError, ZeroDivisionError):
                return reply(
                    "Use a valid fraction."
                    if english
                    else "Donne une fraction valide.",
                    clarify=True,
                )
            verdict = (
                ("Correct." if english else "C’est juste.")
                if proposed == actual
                else (
                    "Check the setup and substitution."
                    if english
                    else "Revois le modèle et le remplacement des valeurs."
                )
            )
            return reply(f"{verdict}\n\n{derivation}")
        prefix = (
            f"{candidate.prompt[english]}\n\n"
            if example or changed_trials is not None
            else ""
        )
        return reply(prefix + derivation)

    lesson = _lesson_topic(text)
    if (
        simpler or re.fullmatch(r"pourquoi cette formule|why this formula", text)
    ) and active_topic:
        # Only repeat authored theory when the preceding turn was about the law.
        if turns and _lesson_topic(normalized(turns[-1].question)):
            lesson = active_topic
    if lesson and include_knowledge:
        identifier, fr, en = LESSONS[lesson]
        try:
            _, concepts = load_corpus(settings.rag.course_path)
        except (OSError, ValueError):
            concepts = []
        source = next(
            (
                c
                for c in concepts
                if c.source_id == identifier and c.source_id not in excluded_sources
            ),
            None,
        )
        if source:
            explanation = en if english else fr
            if simpler and "detail" not in text:
                explanation = explanation.split(". ", 1)[0] + "."
            return reply(explanation, Citation.from_concept(source))

    history = followup_history(question, turns)[-3:]
    if turns and (
        own_answer
        or why
        or alternative
        or simpler
        or wants_graph(question)
        or example
        or correction
        or requested_hint
        or changed_trials is not None
    ):
        history = turns[-2:]
    return solve(
        question,
        settings,
        provider=provider,
        registry=registry,
        include_knowledge=include_knowledge,
        excluded_sources=excluded_sources,
        history=history,
        policy=policy,
        balanced=balanced,
        progress=progress,
        tutoring=True,
    )
