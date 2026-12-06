"""Provider boundary and exact-question scripts for the offline demonstration."""

import json
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import Protocol

from alea.conversation import Turn
from alea.registry import TOOL_REGISTRY, Tool
from alea.retrieval import RetrievalResult
from alea.settings import Language

WIN = (
    "On lance un dé après avoir misé 1 $. Si le résultat est un 5 ou un 6 "
    "on double la mise sinon on la perd. Comment calculer la probabilité "
    "de gagner 1 $ ?"
)
LOSS = (
    "Pour un dé équilibré à six faces, quelle est la probabilité complémentaire "
    "de perdre si 5 et 6 gagnent ?"
)
MOMENT = (
    "Pour un dé équilibré à six faces, quelle est {} du gain net de +1 "
    "sur 5 ou 6 et −1 sinon ?"
)
MEAN = MOMENT.format("l’espérance")
VAR = MOMENT.format("la variance")
MOMENT_QUESTIONS = (
    "Calculez l’espérance du gain.",
    "Calculez la variance de la loi discrète du gain.",
)
MOMENTS = (
    "Pour un dé équilibré, soit X le gain net de +1 sur 5 ou 6 et −1 sinon.\n"
    f"1. {MOMENT_QUESTIONS[0]}\n2. {MOMENT_QUESTIONS[1]}"
)
BIASED = "Quelle est la probabilité de faire 5 ou 6 avec un dé biaisé ?"
COMBINATIONS = (
    "How many unordered combinations of 3 from 8 distinct objects without replacement?"
)
ARRANGEMENTS = (
    "How many ordered arrangements of 3 from 8 distinct objects without replacement?"
)
NORMAL = "Quelle est la densité de la loi normale centrée réduite en zéro ?"
COUNTING_DEMOS = {COMBINATIONS: "combination", ARRANGEMENTS: "arrangement"}
JOINT = "Quelle est la covariance d’une loi jointe ?"
DEMO_QUESTIONS = {
    "win": WIN,
    "loss": LOSS,
    "mean": MEAN,
    "variance": VAR,
    "moments": MOMENTS,
    "biased": BIASED,
    "combinations": COMBINATIONS,
    "arrangements": ARRANGEMENTS,
    "normal": NORMAL,
    "joint": JOINT,
}
DEMO_FOLLOWUPS = {"Et la variance du gain ?": VAR, "And the variance of the gain?": VAR}


@dataclass(frozen=True)
class Request:
    question: str
    context: RetrievalResult
    attempt: int
    feedback: str
    previous_response: str = ""
    remaining_seconds: float | None = None
    language: Language = Language.FR
    registry: Mapping[str, Tool] = field(default_factory=lambda: TOOL_REGISTRY)
    policy: str = "verified"
    history: tuple[Turn, ...] = ()
    progress: Callable[[str], None] | None = None
    tutoring: bool = False


class ProviderError(OSError):
    """A safe diagnostic from an inference adapter."""

    def __init__(
        self, message: str, *, diagnostic: dict[str, object] | None = None
    ) -> None:
        super().__init__(message)
        self.diagnostic = diagnostic


class Provider(Protocol):
    """Return untrusted plan JSON, or raise OSError for an unavailable backend."""

    @property
    def name(self) -> str: ...

    def generate(self, request: Request) -> str: ...


def _step(request: Request, key: str, name: str, **args: object) -> dict[str, object]:
    row: dict[str, object] = dict(id=key, tool=name, args=args)
    available = {hit.concept.source_id for hit in request.context.hits}
    source = next(
        (source for source in request.registry[name].source_ids if source in available),
        "",
    )
    if source:
        row["source"] = source
    return row


@dataclass
class MockProvider:
    responses: tuple[str, ...] = ()
    name = "mock"

    def generate(self, request: Request) -> str:
        if self.responses:
            return self.responses[min(request.attempt - 1, len(self.responses) - 1)]
        question = request.question.strip()
        if request.history and request.history[-1].question in (WIN, LOSS, MEAN, VAR):
            question = DEMO_FOLLOWUPS.get(question, question)
        french = request.language == Language.FR
        if question in COUNTING_DEMOS:
            tool = COUNTING_DEMOS[question]
            if any(candidate.id == tool for candidate in request.context.tools):
                return json.dumps(
                    dict(
                        status="ready",
                        steps=[_step(request, "count", tool, n=8, k=3)],
                        answer_ref="count",
                        assumptions=[],
                    )
                )
        if question == NORMAL and any(
            candidate.id == "normal_pdf" for candidate in request.context.tools
        ):
            return json.dumps(
                dict(
                    status="ready",
                    steps=[
                        _step(request, "density", "normal_pdf", x=0, mean=0, sigma=1)
                    ],
                    answer_ref="density",
                    assumptions=[],
                )
            )
        if question == JOINT:
            return json.dumps(
                dict(
                    status="unsupported",
                    message=(
                        "La covariance d’une loi jointe est hors du périmètre."
                        if french
                        else "Joint covariance is outside the supported scope."
                    ),
                )
            )
        if question == BIASED:
            return json.dumps(
                dict(
                    status="needs_clarification",
                    message=(
                        "Quelles sont les probabilités des faces 5 et 6 ?"
                        if french
                        else "What are the probabilities of faces 5 and 6?"
                    ),
                )
            )
        if question not in (WIN, LOSS, MEAN, VAR, MOMENTS):
            return json.dumps(
                dict(
                    status="unsupported",
                    message=(
                        "Aucun scénario mock pour cet énoncé."
                        if french
                        else "The mock has no script for this question."
                    ),
                )
            )
        required = {"uniform_probability"}
        if question == LOSS:
            required.add("complement_probability")
        moment_tools = {
            MEAN: ("expectation",),
            VAR: ("variance",),
            MOMENTS: ("expectation", "variance"),
        }.get(question, ())
        required.update(moment_tools)

        if not required.issubset(request.registry):
            return json.dumps(
                dict(
                    status="unsupported",
                    message=(
                        "Outils requis indisponibles pour ce scénario mock."
                        if french
                        else "Required tools are unavailable for this mock script."
                    ),
                )
            )

        faces, winning_faces = set(range(1, 7)), {5, 6}
        steps = [
            _step(
                request,
                "win",
                "uniform_probability",
                favorable=len(winning_faces),
                total=len(faces),
            )
        ]
        if question == LOSS:
            steps.append(
                _step(request, "loss", "complement_probability", p={"ref": "win"})
            )
        if moment_tools:
            steps.append(
                _step(
                    request,
                    "loss",
                    "uniform_probability",
                    favorable=len(faces - winning_faces),
                    total=len(faces),
                )
            )
            steps.extend(
                _step(
                    request,
                    tool if question == MOMENTS else "moment",
                    tool,
                    distribution=[[1, {"ref": "win"}], [-1, {"ref": "loss"}]],
                )
                for tool in moment_tools
            )
        assumptions = (
            [
                "Le dé ordinaire à six faces est équilibré."
                if french
                else "The standard six-sided die is fair."
            ]
            if question in (WIN, MOMENTS)
            else []
        )
        if any(step["tool"] not in request.registry for step in steps):
            return json.dumps(
                dict(
                    status="unsupported",
                    message=(
                        "Contexte du scénario incomplet."
                        if french
                        else "The script requires additional retrieved context."
                    ),
                )
            )
        candidates = {candidate.id for candidate in request.context.tools}
        if any(step["tool"] not in candidates for step in steps):
            return json.dumps(
                dict(
                    status="unsupported",
                    message=(
                        "Aucun outil pertinent ne tient dans le contexte disponible."
                        if french
                        else "No relevant tool is available in the bounded context."
                    ),
                )
            )
        evidence = {
            WIN: "on double la mise sinon on la perd",
            LOSS: "perdre si 5 et 6 gagnent",
            MEAN: "gain net de +1 sur 5 ou 6 et −1 sinon",
            VAR: "gain net de +1 sur 5 ou 6 et −1 sinon",
            MOMENTS: "gain net de +1 sur 5 ou 6 et −1 sinon",
        }
        plan: dict[str, object] = dict(
            status="ready",
            steps=steps,
            answer_ref=steps[-1]["id"],
            assumptions=assumptions,
        )
        if question == MOMENTS:
            plan["answer_ref"] = moment_tools[0]
            plan["outcomes"] = [
                dict(question=part, answer_ref=tool, issue="")
                for part, tool in zip(MOMENT_QUESTIONS, moment_tools, strict=True)
            ]
        if question == request.question.strip() and any(
            hit.concept.source_id == "RV-NET-GAIN-001" for hit in request.context.hits
        ):
            plan["grounding"] = dict(
                source="RV-NET-GAIN-001", evidence=evidence[question]
            )
        return json.dumps(plan)
