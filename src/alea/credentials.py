"""Optional project-local credentials for the official Groq endpoint."""

import os
import stat
from pathlib import Path
from tempfile import NamedTemporaryFile

CREDENTIAL = Path(".alea/groq.token")


def valid_token(token: str) -> bool:
    return bool(token) and token.isascii() and all(33 <= ord(c) <= 126 for c in token)


def read_token() -> str:
    """Read only private regular files, without following a final symlink."""
    if CREDENTIAL.parent.is_symlink():
        raise ValueError("Credential directory must not be a symlink.")
    try:
        fd = os.open(CREDENTIAL, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except FileNotFoundError:
        return ""
    with os.fdopen(fd, "r", encoding="ascii") as stream:
        info = os.fstat(stream.fileno())
        if (
            not stat.S_ISREG(info.st_mode)
            or info.st_uid != os.getuid()
            or info.st_mode & 0o077
        ):
            raise ValueError("Saved credential must be a private file owned by you.")
        token = stream.read(4097)
        if len(token) > 4096 or not valid_token(token):
            raise ValueError("Saved credential is invalid. Run make configure.")
        return token


def save_token(token: str) -> None:
    if len(token) > 4096 or not valid_token(token):
        raise ValueError("Invalid credential format.")
    CREDENTIAL.parent.mkdir(mode=0o700, exist_ok=True)
    if CREDENTIAL.parent.is_symlink():
        raise ValueError("Credential directory must not be a symlink.")
    path: Path | None = None
    try:
        with NamedTemporaryFile(
            mode="w", encoding="ascii", dir=CREDENTIAL.parent, delete=False
        ) as stream:
            path = Path(stream.name)
            stream.write(token)
        path.replace(CREDENTIAL)
    finally:
        if path is not None:
            path.unlink(missing_ok=True)
