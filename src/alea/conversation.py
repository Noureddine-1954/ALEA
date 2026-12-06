"""Bounded turn context shared by conversational hosts."""

import re
from collections import deque
from collections.abc import Iterable
from dataclasses import dataclass

MAX_PRIOR_TURNS = 6
MAX_HISTORY_CHARS = 4800
MAX_TURN_QUESTION = 1800
MAX_TURN_SUMMARY = 350


@dataclass(frozen=True)
class Turn:
    question: str
    summary: str = ""
    state: str = ""


def bounded_history(turns: Iterable[Turn]) -> tuple[Turn, ...]:
    """Keep a bounded chronological suffix without rewiring turn roles."""
    selected: list[Turn] = []
    remaining = MAX_HISTORY_CHARS
    for turn in reversed(deque(turns, maxlen=MAX_PRIOR_TURNS)):
        question = turn.question.strip()[:MAX_TURN_QUESTION]
        if not question:
            continue
        summary = turn.summary[:MAX_TURN_SUMMARY]
        remaining -= len(question) + len(summary)
        if remaining < 0:
            break
        selected.append(Turn(question, summary, turn.state[:64]))
    return tuple(reversed(selected))


def read_history(value: object) -> tuple[Turn, ...]:
    if not isinstance(value, list) or len(value) > MAX_PRIOR_TURNS:
        raise ValueError("Expected up to six previous turns")
    turns: list[Turn] = []
    for item in value:
        if (
            not isinstance(item, dict)
            or not {"question", "summary"} <= item.keys()
            or item.keys() - {"question", "summary", "state"}
            or not isinstance(state := item.get("state", ""), str)
            or not isinstance(question := item["question"], str)
            or not isinstance(summary := item["summary"], str)
        ):
            raise ValueError("Invalid conversation turn")
        turns.append(Turn(question, summary, state))
    return bounded_history(turns)


def followup_history(question: str, turns: Iterable[Turn]) -> tuple[Turn, ...]:
    """Only forward history when the new question refers to the conversation."""
    followup = re.search(
        r"^(?:et|and|what about|pourquoi\s+(?:ce|cette|\d)|why\s+(?:is|does|\d))\b|"
        r"\b(?:même (?:cas|tirage|exercice)|previous (?:answer|exercise)|"
        r"same (?:case|draw|exercise|sample)|cet exemple|ce résultat|"
        r"(?:première|deuxième|second) question|"
        r"sa variance|son espérance|its (?:variance|mean)|"
        r"d[’']en obtenir|la réponse précédente|le résultat précédent)\b",
        question.strip(),
        re.IGNORECASE,
    )
    return bounded_history(turns) if followup else ()
