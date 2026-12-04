"""Provider boundary and exact-question scripts for the offline demonstration."""

import json
from dataclasses import dataclass
from typing import Protocol

from alea.registry import TOOL_REGISTRY
from alea.retrieval import RetrievalResult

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
BIASED = "Quelle est la probabilité de faire 5 ou 6 avec un dé biaisé ?"
DEMO_QUESTIONS = {
    "win": WIN,
    "loss": LOSS,
    "mean": MEAN,
    "variance": VAR,
    "biased": BIASED,
}


@dataclass(frozen=True)
class Request:
    question: str
    context: RetrievalResult
    attempt: int
    feedback: str
    previous_response: str = ""


class Provider(Protocol):
    """Return untrusted plan JSON, or raise OSError for an unavailable backend."""

    name: str

    def generate(self, request: Request) -> str: ...


def _step(key: str, name: str, **args: object) -> dict[str, object]:
    return dict(id=key, tool=name, args=args, source=TOOL_REGISTRY[name].source_ids[0])


@dataclass
class MockProvider:
    responses: tuple[str, ...] = ()
    name = "mock"

    def generate(self, request: Request) -> str:
        if self.responses:
            return self.responses[min(request.attempt - 1, len(self.responses) - 1)]
        question = request.question.strip()
        if question == BIASED:
            return json.dumps(
                dict(
                    status="needs_clarification",
                    message="Quelles sont les probabilités des faces 5 et 6 ?",
                )
            )
        if question not in (WIN, LOSS, MEAN, VAR):
            return json.dumps(
                dict(
                    status="unsupported", message="Aucun scénario mock pour cet énoncé."
                )
            )
        faces, winning_faces = set(range(1, 7)), {5, 6}
        steps = [
            _step(
                "win",
                "uniform_probability",
                favorable=len(winning_faces),
                total=len(faces),
            )
        ]
        if question == LOSS:
            steps.append(_step("loss", "complement_probability", p={"ref": "win"}))
        if question in (MEAN, VAR):
            steps.append(
                _step(
                    "loss",
                    "uniform_probability",
                    favorable=len(faces - winning_faces),
                    total=len(faces),
                )
            )
            steps.append(
                _step(
                    "moment",
                    "expectation" if question == MEAN else "variance",
                    distribution=[[1, {"ref": "win"}], [-1, {"ref": "loss"}]],
                )
            )
        assumptions = (
            ["Le dé ordinaire à six faces est équilibré."] if question == WIN else []
        )
        sources = {hit.concept.source_id for hit in request.context.hits}
        tools = {candidate.id for candidate in request.context.tools}
        if "RV-NET-GAIN-001" not in sources or any(
            step["tool"] not in tools for step in steps
        ):
            return json.dumps(
                dict(status="unsupported", message="Contexte du scénario incomplet.")
            )
        evidence = {
            WIN: "on double la mise sinon on la perd",
            LOSS: "perdre si 5 et 6 gagnent",
            MEAN: "gain net de +1 sur 5 ou 6 et −1 sinon",
            VAR: "gain net de +1 sur 5 ou 6 et −1 sinon",
        }
        return json.dumps(
            dict(
                status="ready",
                steps=steps,
                answer_ref=steps[-1]["id"],
                assumptions=assumptions,
                grounding=dict(source="RV-NET-GAIN-001", evidence=evidence[question]),
            )
        )
