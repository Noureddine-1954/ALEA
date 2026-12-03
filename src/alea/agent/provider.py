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
    "Pour un dé équilibré à six faces, quelle est la probabilité complémentaire de perdre "
    "si 5 et 6 gagnent ?"
)
MOMENT = "Pour un dé équilibré à six faces, quelle est {} du gain net de +1 sur 5 ou 6 et −1 sinon ?"
MEAN = MOMENT.format("l’espérance")
VAR = MOMENT.format("la variance")
BIASED = "Quelle est la probabilité de faire 5 ou 6 avec un dé biaisé ?"


@dataclass(frozen=True)
class Request:
    question: str
    context: RetrievalResult
    attempt: int
    feedback: str
    previous_response: str = ""


class Provider(Protocol):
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
        steps = [_step("win", "uniform_probability", favorable=2, total=6)]
        if question == LOSS:
            steps.append(_step("loss", "complement_probability", p={"ref": "win"}))
        if question in (MEAN, VAR):
            steps.append(_step("loss", "uniform_probability", favorable=4, total=6))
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
        return json.dumps(
            dict(
                status="ready",
                steps=steps,
                answer_ref=steps[-1]["id"],
                assumptions=assumptions,
            )
        )
