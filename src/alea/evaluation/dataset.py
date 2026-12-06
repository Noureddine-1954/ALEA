"""Read authored benchmark cases without exposing labels to inference."""

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import cast

from alea.evaluation.scoring import ExpectedStatus, compare
from alea.registry import TOOL_REGISTRY
from alea.settings import Language, MathSettings


@dataclass(frozen=True)
class Question:
    """Inference input with no evaluation labels."""

    id: str
    language: Language
    question: str


@dataclass(frozen=True)
class Case:
    id: str
    family: str
    chapter: str
    language: Language
    question: str
    status: ExpectedStatus
    expected: object
    approximate: bool
    sources: tuple[str, ...]
    target_tool: str | None
    arguments: dict[str, object] | None
    clarification: tuple[tuple[str, ...], ...]
    difficulty: str | None = None


def _text(value: object) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Expected nonempty benchmark text")
    return value


def _list(value: object) -> list[object]:
    if not isinstance(value, list):
        raise ValueError("Expected benchmark array")
    return value


def load_cases(path: Path) -> tuple[str, list[Case]]:
    raw = path.read_bytes()
    cases: list[Case] = []
    ids: set[str] = set()
    questions: set[str] = set()
    for line in raw.decode("utf-8").splitlines():
        row: object = json.loads(line)
        if not isinstance(row, dict):
            raise ValueError("Expected a benchmark case object")
        identifier, question = _text(row["id"]), _text(row["question"])
        normalized = " ".join(question.casefold().split())
        if identifier in ids or normalized in questions:
            raise ValueError(f"Duplicate benchmark case {identifier}")
        ids.add(identifier)
        questions.add(normalized)
        status = row["status"]
        if status not in ("solved", "needs_clarification", "unsupported"):
            raise ValueError(f"Invalid target status for {identifier}")
        expected: object = row.get("expected")
        approximate = row.get("approximate", False)
        tool = row.get("target_tool")
        arguments = row.get("arguments")
        if type(approximate) is not bool or (
            status == "solved"
            and not compare(expected, expected, approximate, MathSettings())
        ):
            raise ValueError(f"Invalid result annotation for {identifier}")
        if tool is not None and (
            not isinstance(tool, str)
            or tool not in TOOL_REGISTRY
            or not isinstance(arguments, dict)
            or arguments.keys() != TOOL_REGISTRY[tool].parameter_schema.keys()
        ):
            raise ValueError(f"Invalid tool annotation for {identifier}")
        criteria = tuple(
            tuple(_text(alias) for alias in _list(group))
            for group in _list(row.get("clarification", []))
        )
        if status == "needs_clarification" and (not criteria or not all(criteria)):
            raise ValueError(f"Missing clarification rubric for {identifier}")
        _text(row["oracle"])
        cases.append(
            Case(
                identifier,
                _text(row["family"]),
                _text(row["chapter"]),
                Language(_text(row["language"])),
                question,
                status,
                expected,
                approximate,
                tuple(_text(source) for source in _list(row.get("sources", []))),
                tool,
                cast("dict[str, object] | None", arguments),
                criteria,
                _text(row["difficulty"]) if row.get("difficulty") else None,
            )
        )
    if not cases:
        raise ValueError("Empty benchmark dataset")
    return hashlib.sha256(raw).hexdigest(), cases


def check_split(development: list[Case], heldout: list[Case]) -> None:
    if {c.family for c in development} & {c.family for c in heldout}:
        raise ValueError(
            "Benchmark families overlap across development and held-out splits"
        )

    def normalize(c: Case) -> str:
        return " ".join(c.question.casefold().split())

    if {normalize(c) for c in development} & {normalize(c) for c in heldout}:
        raise ValueError("Benchmark questions overlap across splits")
