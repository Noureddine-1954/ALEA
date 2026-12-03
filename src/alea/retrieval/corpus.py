"""Load complete concept sections with file-local provenance."""

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path

HEADING = re.compile(r"## ([A-Z][A-Z0-9]*(?:-[A-Z0-9]+)+) — (.+)")
FIELD = re.compile(r"- (Source|Verification|Applicability|Formula|Related): (.+)")


@dataclass(frozen=True)
class Concept:
    source_id: str
    title: str
    file: str
    source: str
    verification: str
    applicability: str
    formula: str
    related: tuple[str, ...]
    excerpt: str


def parse_markdown(document: str, filename: str) -> list[Concept]:
    """Read level-two concept headings, retaining the complete Markdown body."""
    sections: list[tuple[str, str, list[str]]] = []
    fence = ""
    for line in document.splitlines():
        marker = re.match(r"^ {0,3}(`{3,}|~{3,})", line)
        if not fence and line.startswith("## "):
            heading = HEADING.fullmatch(line.rstrip())
            if heading is None:
                raise ValueError(f"Invalid concept heading in {filename}: {line}")
            sections.append((heading[1], heading[2], []))
            continue
        if marker and not fence:
            fence = marker[1]
        elif fence and re.fullmatch(
            r" {0,3}" + fence[0] + "{" + str(len(fence)) + r",}\s*", line
        ):
            fence = ""
        if sections:
            sections[-1][2].append(line)

    concepts = []
    for source_id, title, lines in sections:
        metadata: dict[str, str] = {}
        for line in "\n".join(lines).strip().splitlines():
            field = FIELD.fullmatch(line)
            if field is None:
                break
            if field[1] in metadata:
                raise ValueError(f"Duplicate {field[1]} for {source_id}")
            metadata[field[1]] = field[2].strip()
        for key in ("Source", "Verification", "Applicability"):
            if not metadata.get(key):
                raise ValueError(f"Missing {key} for {source_id} in {filename}")
        excerpt = "\n".join(lines).strip()
        related = tuple(x.strip() for x in metadata.get("Related", "").split(",") if x)
        concepts.append(
            Concept(
                source_id,
                title,
                filename,
                metadata["Source"],
                metadata["Verification"],
                metadata["Applicability"],
                metadata.get("Formula", ""),
                related,
                excerpt,
            )
        )
    return concepts


def load_corpus(path: Path) -> tuple[str, list[Concept]]:
    """Hash relative names and exact bytes of the same snapshot used for parsing."""
    files = sorted(path.rglob("*.md")) if path.is_dir() else [path]
    base = path if path.is_dir() else path.parent
    digest = hashlib.sha256()
    concepts: list[Concept] = []
    ids: set[str] = set()
    for file in files:
        name = file.relative_to(base).as_posix()
        content = file.read_bytes()
        for part in (name.encode(), content):
            digest.update(len(part).to_bytes(8, "big"))
            digest.update(part)
        for concept in parse_markdown(content.decode("utf-8"), name):
            if concept.source_id in ids:
                raise ValueError(f"Duplicate source ID: {concept.source_id}")
            ids.add(concept.source_id)
            concepts.append(concept)
    if not concepts:
        raise ValueError(f"No concept headings in {path}")
    return digest.hexdigest(), concepts
