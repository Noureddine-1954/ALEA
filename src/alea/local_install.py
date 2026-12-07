"""Provision the checksum-pinned Ollama CLI inside the checkout."""

import hashlib
import os
import platform
import tarfile
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen

VERSION = "0.40.21"
RELEASE = f"https://github.com/ollama/ollama/releases/download/v{VERSION}"
ASSETS = {
    ("Linux", "x86_64"): (
        "ollama-linux-amd64.tar.zst",
        "cd138f8e33433ad7d5c227859e7dc04f6333e69fb1ad1729da5d972602064d7b",
        "bin/ollama",
    ),
    ("Linux", "aarch64"): (
        "ollama-linux-arm64.tar.zst",
        "3c1ea88ea926ff2996ded5d2062a4fca3cccde198b2b3997603b10d121a8be67",
        "bin/ollama",
    ),
    ("Darwin", "universal"): (
        "ollama-darwin.tgz",
        "f6eb3742fafa6ed9bfe337ddcb8047a4fc369bb75f4eb4097761624e19c012ac",
        "ollama",
    ),
}


def ollama_binary(*, install: bool) -> str | None:
    system = platform.system()
    machine = "universal" if system == "Darwin" else platform.machine()
    asset = ASSETS.get((system, machine))
    if asset is None:
        if install:
            raise ValueError(
                f"Automatic Ollama setup is unavailable on {system} {machine}."
            )
        return None
    name, checksum, binary = asset
    destination = Path(".cache/local", f"ollama-{VERSION}").resolve()
    executable = destination / binary
    if os.access(executable, os.X_OK) and executable.is_file():
        return str(executable)
    if not install:
        return None

    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".ollama-", dir=destination.parent) as work:
        staging = Path(work, "runtime")
        staging.mkdir()
        archive = Path(work, name)
        print(f"Downloading Ollama {VERSION} ({name})…", flush=True)
        digest = hashlib.sha256()
        with (
            urlopen(f"{RELEASE}/{name}", timeout=60) as response,
            archive.open("wb") as out,
        ):
            size = 0
            for chunk in iter(lambda: response.read(1 << 20), b""):
                out.write(chunk)
                digest.update(chunk)
                size += len(chunk)
                if size % (256 << 20) == 0:
                    print(f"Ollama download · {size >> 20} MiB", flush=True)
        if digest.hexdigest() != checksum:
            raise ValueError("Downloaded Ollama archive checksum mismatch.")
        print("Unpacking Ollama into the checkout…", flush=True)
        try:
            with tarfile.open(archive, "r|*") as reader:
                reader.extractall(staging, filter="data")
        except tarfile.TarError as error:
            raise ValueError(f"Could not unpack the Ollama release: {error}") from error
        if not (staging / binary).is_file() or not os.access(staging / binary, os.X_OK):
            raise ValueError(
                "The Ollama archive did not contain the expected executable."
            )
        try:
            staging.rename(destination)
        except OSError:
            if not executable.is_file() or not os.access(executable, os.X_OK):
                raise
    return str(executable)
