"""Finite Kaggle batch job. The preparation script embeds the run settings."""

import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from time import monotonic, sleep
from zipfile import ZipFile

SPEC_JSON = "{}"


def fingerprint(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def main() -> None:
    spec = json.loads(SPEC_JSON)
    root = Path("/kaggle/input")

    def locate(name: str, digest: str) -> Path:
        for item in root.rglob(name):
            if item.is_file() and fingerprint(item) == digest:
                return item
        raise ValueError(f"Attached asset missing or changed: {name}")

    work = Path("/kaggle/working")
    stage = Path("/tmp") / spec["run_id"]
    stage.mkdir()
    archive = locate("alea-batch.zip", spec["archive_sha256"])
    with ZipFile(archive) as bundle:
        bundle.extractall(stage)
    server = stage / "llama-server"
    shutil.copyfile(locate(spec["server"], spec["server_sha256"]), server)
    server.chmod(0o700)
    model = locate(spec["gguf"], spec["gguf_sha256"])
    environment = {
        **os.environ,
        "PYTHONPATH": str(stage / "src"),
        "ALEA_RUN_COMMIT": spec["commit"],
    }
    overrides = {
        "model.id": spec["model"],
        "model.context_window": spec["context"],
        "model.max_output_tokens": spec["max_tokens"],
        "model.temperature": spec["temperature"],
        "model.seed": spec["seed"],
        "model.quantization": spec["quantization"],
        "model.revision": spec["revision"],
        "model.threads": spec["threads"],
        "model.gpu_layers": spec["gpu_layers"],
        "evaluation.seed": spec["seed"],
        "evaluation.repetitions": spec["repetitions"],
    }
    command = [
        str(server),
        "--host",
        "127.0.0.1",
        "--port",
        "8080",
        "--model",
        str(model),
        "--alias",
        spec["model"],
        "--ctx-size",
        str(spec["context"]),
        "--threads",
        str(spec["threads"]),
        "--gpu-layers",
        str(spec["gpu_layers"]),
    ]
    args = [
        sys.executable,
        "-m",
        "alea.evaluation.run",
        "--config",
        str(stage / "config/default.toml"),
        "--profile",
        "local",
        "--split",
        spec["split"],
        "--output",
        str(work / "results"),
    ]
    for mode in spec["modes"]:
        args.extend(["--mode", mode])
    for key, value in overrides.items():
        args.extend(["--set", key, str(value)])
    with (
        (stage / "server.log").open("wb") as log,
        subprocess.Popen(
            command, stdout=log, stderr=subprocess.STDOUT, cwd=stage
        ) as inference,
    ):
        try:
            import http.client

            deadline = monotonic() + spec["startup_timeout"]
            while True:
                if inference.poll() is not None or monotonic() >= deadline:
                    raise RuntimeError("llama-server failed to become healthy")
                connection = http.client.HTTPConnection("127.0.0.1", 8080, timeout=2)
                try:
                    connection.request("GET", "/health")
                    with connection.getresponse() as response:
                        if response.status == 200:
                            break
                except (OSError, http.client.HTTPException):
                    pass
                finally:
                    connection.close()
                sleep(1)
            subprocess.run(
                args, check=True, env=environment, cwd=stage, timeout=spec["timeout"]
            )
            with (work / "results/receipt.json").open("x", encoding="utf-8") as receipt:
                json.dump(
                    {
                        "run_id": spec["run_id"],
                        "archive_sha256": spec["archive_sha256"],
                    },
                    receipt,
                )
        finally:
            if inference.poll() is None:
                inference.terminate()
                try:
                    inference.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    inference.kill()


if __name__ == "__main__":
    main()
