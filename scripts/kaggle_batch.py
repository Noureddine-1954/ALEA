"""Stage and operate explicit private Kaggle benchmark jobs."""

import argparse
import hashlib
import json
import re
import shlex
import subprocess
from pathlib import Path
from time import monotonic, sleep
from uuid import uuid4
from zipfile import ZIP_DEFLATED, ZipFile

from alea.config import load_settings

ROOT = Path(__file__).resolve().parents[1]
SLUG = r"[a-zA-Z0-9_-]+/[a-zA-Z0-9_-]+"
OUTPUT_PATTERN = (
    r"(^|/)(results\.json|predictions\.csv|predictions\.partial\.jsonl"
    r"|report\.md|manifest\.json|receipt\.json)$"
)


def sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def stage(
    args: argparse.Namespace, kernel: str, accelerator: str, timeout: int
) -> None:
    if not re.fullmatch(SLUG, kernel) or not re.fullmatch(SLUG, args.dataset):
        raise ValueError("Use owner/slug identifiers for kernel and staging dataset")
    if not re.fullmatch(SLUG, args.assets) or args.assets == args.dataset:
        raise ValueError("Specify a separate private runtime assets dataset")
    for path in (args.server, args.gguf):
        if not path.is_file() or path.is_symlink():
            raise ValueError(
                "Use regular local files for computing reference asset hashes"
            )
    run_id = uuid4().hex
    output: Path = args.directory
    output.mkdir(parents=True)
    (output / "kernel").mkdir()
    (output / "dataset").mkdir()
    files = [
        *sorted((ROOT / "src/alea").rglob("*.py")),
        *sorted((ROOT / "src/alea/prompts").glob("*.txt")),
        ROOT / "config/default.toml",
        ROOT / "config/profiles/local.toml",
        ROOT / "config/vocabulary.toml",
        ROOT / "knowledge/supplementary/cours.md",
        ROOT / "data/evaluation/benchmark-dev.jsonl",
        ROOT / "data/evaluation/benchmark-test.jsonl",
    ]
    archive = output / "dataset/alea-batch.zip"
    with ZipFile(archive, "x", compression=ZIP_DEFLATED) as zipfile:
        for path in files:
            if path.is_symlink():
                raise ValueError("Cannot package a symbolic link")
            zipfile.write(path, path.relative_to(ROOT).as_posix())
    try:
        commit = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
            timeout=5,
        ).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        commit = ""
    spec = {
        "run_id": run_id,
        "kernel": kernel,
        "archive_sha256": sha256(archive),
        "commit": commit,
        "dataset": args.dataset,
        "assets": args.assets,
        "server": args.server.name,
        "server_sha256": sha256(args.server),
        "gguf": args.gguf.name,
        "gguf_sha256": sha256(args.gguf),
        "split": args.split,
        "modes": args.mode or ["A", "B", "C", "D", "E"],
        "model": args.model,
        "quantization": args.quantization,
        "revision": args.revision,
        "context": args.context,
        "threads": args.threads,
        "gpu_layers": args.gpu_layers,
        "max_tokens": args.max_tokens,
        "temperature": args.temperature,
        "seed": args.seed,
        "repetitions": args.repetitions,
        "startup_timeout": args.startup_timeout,
        "timeout": timeout,
        "accelerator": accelerator,
    }
    template = (ROOT / "remote/kaggle/entrypoint.py").read_text(encoding="utf-8")
    (output / "kernel/run.py").write_text(
        template.replace('SPEC_JSON = "{}"', f"SPEC_JSON = {json.dumps(spec)!r}", 1),
        encoding="utf-8",
    )
    write_json(output / "submission.json", spec)
    write_json(
        output / "kernel/kernel-metadata.json",
        {
            "id": kernel,
            "title": args.title,
            "code_file": "run.py",
            "language": "python",
            "kernel_type": "script",
            "is_private": True,
            "enable_gpu": bool(accelerator),
            "enable_internet": False,
            "dataset_sources": [args.dataset, args.assets],
            **({"machine_shape": accelerator} if accelerator else {}),
        },
    )
    write_json(
        output / "dataset/dataset-metadata.json",
        {
            "id": args.dataset,
            "title": args.title + " Inputs",
            "licenses": [{"name": args.license}],
        },
    )
    print(shlex.join(["kaggle", "datasets", "create", "-p", str(output / "dataset")]))
    print(shlex.join(["python", "scripts/kaggle_batch.py", "submit", str(output)]))


def write_json(path: Path, value: object) -> None:
    with path.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, indent=2)


def kaggle(*args: str, timeout: int = 60) -> str:
    result = subprocess.run(
        ["kaggle", *args], capture_output=True, text=True, timeout=timeout
    )
    if result.returncode:
        raise ValueError(
            f"Kaggle {args[0]} {args[1]} failed (exit {result.returncode})"
        )
    return result.stdout


def operate(args: argparse.Namespace, poll_interval: int) -> None:
    spec = json.loads((args.directory / "submission.json").read_text(encoding="utf-8"))
    kernel = spec["kernel"]
    if not re.fullmatch(SLUG, kernel):
        raise ValueError("Invalid stored kernel identifier")
    if args.command == "submit":
        command = [
            "kernels",
            "push",
            "-p",
            str(args.directory / "kernel"),
            "--timeout",
            str(spec["timeout"]),
        ]
        if spec["accelerator"]:
            command += ["--accelerator", spec["accelerator"]]
        kaggle(*command, timeout=180)
        print(f"Submitted {kernel}. Pass its version to status and fetch.")
        return
    target = f"{kernel}/{args.version}"
    if args.command == "status":
        deadline = monotonic() + spec["timeout"]
        while True:
            status = kaggle("kernels", "status", target).strip()
            match = re.search(r"KernelWorkerStatus\.([A-Z_]+)", status, re.I)
            state = (
                match[1].lower() if match else status.strip('" ').lower().split()[-1:]
            )
            state = state[0] if isinstance(state, list) and state else state
            print(state, flush=True)
            if not args.wait or state in {
                "complete",
                "error",
                "failed",
                "cancelled",
                "canceled",
            }:
                return
            if monotonic() >= deadline:
                raise ValueError(
                    "Monitoring deadline reached. Query this version again."
                )
            sleep(min(60, poll_interval, max(0, deadline - monotonic())))
    else:
        destination = args.directory / f"version-{args.version}"
        destination.mkdir()
        kaggle(
            "kernels",
            "output",
            target,
            "-p",
            str(destination),
            "--file-pattern",
            OUTPUT_PATTERN,
            timeout=180,
        )
        receipts = list(destination.rglob("receipt.json"))
        if len(receipts) != 1:
            raise ValueError("Missing or ambiguous Kaggle completion receipt")
        receipt = json.loads(receipts[0].read_text(encoding="utf-8"))
        manifest = json.loads(
            (receipts[0].parent / "manifest.json").read_text(encoding="utf-8")
        )
        dataset = ROOT / f"data/evaluation/benchmark-{spec['split']}.jsonl"
        # Compare with the staged inputs. The local dataset may have changed.
        with ZipFile(args.directory / "dataset/alea-batch.zip") as archive:
            digest = hashlib.sha256(archive.read(dataset.relative_to(ROOT).as_posix()))
        if (
            receipt["run_id"] != spec["run_id"]
            or receipt["archive_sha256"] != spec["archive_sha256"]
            or manifest["dataset_sha256"] != digest.hexdigest()
            or manifest["git_commit"] != (spec["commit"] or None)
            or manifest["model"]["id"] != spec["model"]
        ):
            raise ValueError("Remote results do not match the staged run")
        print(destination)


def positive(value: str) -> int:
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("Expected a positive integer")
    return number


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path)
    commands = parser.add_subparsers(dest="command", required=True)
    prep = commands.add_parser("prepare")
    prep.add_argument("directory", type=Path)
    for key in ("dataset", "assets", "model", "license"):
        prep.add_argument("--" + key, required=True)
    for key in ("server", "gguf"):
        prep.add_argument("--" + key, type=Path, required=True)
    prep.add_argument("--kernel")
    prep.add_argument("--accelerator")
    prep.add_argument("--timeout", type=positive)
    prep.add_argument("--title", default="ALEA Probability Evaluation")
    prep.add_argument("--split", choices=("dev", "test"), default="dev")
    prep.add_argument("--mode", choices=tuple("ABCDE"), action="append")
    prep.add_argument("--context", type=positive, default=4096)
    prep.add_argument("--threads", type=positive, default=4)
    prep.add_argument("--gpu-layers", type=int, default=0)
    prep.add_argument("--revision", default="")
    prep.add_argument("--quantization", default="")
    prep.add_argument("--max-tokens", type=positive, default=768)
    prep.add_argument("--temperature", type=float, default=0.0)
    prep.add_argument("--seed", type=int, default=42)
    prep.add_argument("--repetitions", type=positive, default=1)
    prep.add_argument("--startup-timeout", type=positive, default=120)
    for name in ("submit", "status", "fetch"):
        action = commands.add_parser(name)
        action.add_argument("directory", type=Path)
        if name != "submit":
            action.add_argument("--version", type=positive, required=True)
        if name == "status":
            action.add_argument("--wait", action="store_true")
    args = parser.parse_args()
    try:
        remote = load_settings(args.config).remote
        if args.command == "prepare":
            stage(
                args,
                args.kernel or remote.kaggle_kernel,
                args.accelerator
                if args.accelerator is not None
                else remote.kaggle_accelerator,
                args.timeout or remote.kaggle_timeout_seconds,
            )
        else:
            operate(args, remote.poll_interval_seconds)
    except KeyboardInterrupt:
        return 130
    except (OSError, ValueError, KeyError, subprocess.TimeoutExpired) as error:
        parser.error(str(error))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
