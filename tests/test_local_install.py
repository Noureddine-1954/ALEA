"""Check local runtime installation without contacting a release server."""

import hashlib
import io
import os
import tarfile
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from alea import local_install


@pytest.mark.parametrize("correct_checksum", [True, False])
def test_ollama_archive_is_checked_and_reused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, correct_checksum: bool
) -> None:
    monkeypatch.chdir(tmp_path)
    data = io.BytesIO()
    with tarfile.open(fileobj=data, mode="w:gz") as archive:
        executable = tarfile.TarInfo("bin/ollama")
        executable.mode = 0o755
        executable.size = 4
        archive.addfile(executable, io.BytesIO(b"test"))
    digest = hashlib.sha256(data.getvalue()).hexdigest()
    monkeypatch.setattr("alea.local_install.platform.system", lambda: "Linux")
    monkeypatch.setattr("alea.local_install.platform.machine", lambda: "x86_64")
    monkeypatch.setitem(
        local_install.ASSETS,
        ("Linux", "x86_64"),
        ("test.tar.gz", digest if correct_checksum else "0" * 64, "bin/ollama"),
    )
    download = MagicMock(return_value=io.BytesIO(data.getvalue()))
    monkeypatch.setattr(local_install, "urlopen", download)
    assert local_install.ollama_binary(install=False) is None
    download.assert_not_called()
    if correct_checksum:
        installed = local_install.ollama_binary(install=True)
        assert installed and os.access(installed, os.X_OK)
        assert Path(installed).read_bytes() == b"test"
        assert local_install.ollama_binary(install=True) == installed
    else:
        with pytest.raises(ValueError, match="checksum mismatch"):
            local_install.ollama_binary(install=True)
        assert not list(Path(".cache/local").iterdir())
    download.assert_called_once()
