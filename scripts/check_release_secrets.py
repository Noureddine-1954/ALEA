"""Check publishable source for common credential formats without printing values."""

import argparse
import re
import subprocess
import sys
from pathlib import Path

PATTERNS = {
    "Groq token": rb"gsk_[A-Za-z0-9]{20,}",
    "GitHub token": rb"(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,})",
    "AWS key ID": rb"(?:AKIA|ASIA)[A-Z0-9]{16}",
    "OpenAI token": rb"sk-(?:proj-|svcacct-)?[A-Za-z0-9_-]{32,}",
    "private key": rb"-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY-----",
    "Cloudflare token assignment": (
        rb"(?im)^\s*(?:export\s+)?CLOUDFLARE_API_TOKEN\s*=\s*"
        rb"""["']?[A-Za-z0-9_-]{32,}"""
    ),
}
FORBIDDEN = {".grok_api_key", ".groq_key", ".dev.vars", "groq.token"}
IGNORED_BINARY = {".woff2", ".png", ".jpg", ".pdf", ".svgz"}


def git(*args: str) -> bytes:
    return subprocess.check_output(("git", *args))


def findings(path: str, raw: bytes) -> list[str]:
    if Path(path).name in FORBIDDEN:
        return ["credential file"]
    if Path(path).suffix in IGNORED_BINARY:
        return []
    return [name for name, pattern in PATTERNS.items() if re.search(pattern, raw)]


def current() -> bool:
    tracked = set(git("ls-files", "-z", "--cached").decode().split("\0")) - {""}
    untracked = set(
        git("ls-files", "-z", "--others", "--exclude-standard").decode().split("\0")
    ) - {""}
    flagged = False
    for name in sorted(tracked | untracked):
        path = Path(name)
        if path.is_file() and not path.is_symlink():
            for finding in findings(name, path.read_bytes()):
                print(f"Working tree: {name}: {finding}")
                flagged = True
    for name in sorted(tracked):
        if Path(name).name in FORBIDDEN:
            print(f"Index: {name}: credential file")
            flagged = True
        elif Path(name).suffix not in IGNORED_BINARY:
            for finding in findings(name, git("show", f":{name}")):
                print(f"Index: {name}: {finding}")
                flagged = True
    return flagged


def history() -> bool:
    flagged = False
    seen: dict[str, bytes] = {}
    for commit in git("rev-list", "--all").decode().splitlines():
        for entry in git("ls-tree", "-rz", commit).decode().split("\0"):
            if not entry:
                continue
            info, name = entry.split("\t", 1)
            mode, kind, blob = info.split()
            if (
                kind != "blob"
                or mode == "120000"
                or Path(name).suffix in IGNORED_BINARY
            ):
                continue
            if blob not in seen:
                seen[blob] = git("cat-file", "blob", blob)
            for finding in findings(name, seen[blob]):
                print(f"{commit}: {name}: {finding}")
                flagged = True
    return flagged


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--history", action="store_true", help="Scan all local refs.")
    args = parser.parse_args()
    return int(history() if args.history else current())


if __name__ == "__main__":
    sys.exit(main())
