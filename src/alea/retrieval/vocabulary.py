"""Bilingual phrase normalization shared by indexing and querying."""

import re
import tomllib
import unicodedata
from collections.abc import Iterator
from pathlib import Path


def _words(text: str) -> list[str]:
    text = unicodedata.normalize("NFKC", text).casefold()
    # Preserve the French noun before accent folding collides with de/des.
    text = re.sub(r"\bdés?\b", "die", text)
    text = "".join(
        c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c)
    )
    text = text.replace("∩", " intersection ")
    text = text.replace("∪", " union ")
    text = re.sub(
        r"(p\s*\([^()]*)\|([^()]*\))",
        r"\1 conditional \2",
        text,
    )
    return re.findall(r"[^\W_]+|>=|<=|[≥≤]", text)


class Vocabulary:
    def __init__(self, path: Path) -> None:
        with path.open("rb") as stream:
            config = tomllib.load(stream)
        stop = config.get("stop_words", [])
        groups = config.get("synonyms", {})
        if not isinstance(stop, list) or not all(isinstance(w, str) for w in stop):
            raise ValueError("stop_words must be an array of strings")
        if not isinstance(groups, dict):
            raise ValueError("synonyms must be a TOML table")
        self.stop = set(_words(" ".join(stop)))
        self.phrases: dict[tuple[str, ...], str] = {}
        for canonical, aliases in groups.items():
            if (
                not isinstance(aliases, list)
                or not all(isinstance(w, str) for w in aliases)
                or _words(canonical) != [canonical]
            ):
                raise ValueError(f"Invalid synonym group: {canonical}")
            for alias in [canonical, *aliases]:
                phrase = tuple(_words(alias))
                if (
                    not phrase
                    or self.phrases.setdefault(phrase, canonical) != canonical
                ):
                    raise ValueError(f"Empty or conflicting synonym: {alias}")
        self.longest = max(map(len, self.phrases), default=1)

    def tokens(self, text: str) -> Iterator[str]:
        words = _words(text)
        i = 0
        while i < len(words):
            for size in range(min(self.longest, len(words) - i), 0, -1):
                end = i + size
                token = self.phrases.get(tuple(words[i:end]))
                if token is not None:
                    yield token
                    i += size
                    break
            else:
                if words[i] not in self.stop and not words[i].isdecimal():
                    yield words[i]
                i += 1
