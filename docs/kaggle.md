# Optional Kaggle GPU batch evaluation

This workflow uses the official Kaggle CLI and a finite private Python script
job. Keep credentials in your local Kaggle CLI credential store. The job
uses an attached private runtime dataset, loopback inference, and a frozen
copy of ALEA's standard-library package. Configure a Linux x86-64
llama-server binary with compatible GPU drivers and dependencies. Upload
its authorized binary and a pinned authorized GGUF in a separate private
runtime dataset. The exact bytes of both files are verified before use.
The batch bundle does not include original course sources or credentials.

After confirming account access, GPU entitlement, ownership, dataset
licenses, and permission to send the bundled corpus and exercises, choose
new dataset and kernel slugs for each experiment. Install the official CLI
at an approved pinned version in its own environment. Preparation runs
locally and does not contact Kaggle.

```sh
uv run --locked --offline python scripts/kaggle_batch.py prepare runs/kaggle-example \
  --kernel OWNER/alea-run-001 --dataset OWNER/alea-input-001 \
  --assets OWNER/approved-runtime --server /path/to/llama-server \
  --gguf /path/to/model.gguf --model experiment-alias \
  --revision PINNED_MODEL_REVISION --quantization Q4_K_M \
  --license AUTHORIZED_LICENSE --accelerator NvidiaTeslaT4 --gpu-layers 99 \
  --timeout 7200 --split dev
```

Review the staged allowlisted archive and metadata. After approval of the
upload and execution, run the following from the project root:

```sh
kaggle datasets create -p runs/kaggle-example/dataset
kaggle datasets status OWNER/alea-input-001
uv run --locked --offline python scripts/kaggle_batch.py submit runs/kaggle-example
uv run --locked --offline python scripts/kaggle_batch.py status runs/kaggle-example \
  --version 1 --wait
uv run --locked --offline python scripts/kaggle_batch.py fetch runs/kaggle-example \
  --version 1
```

Use the actual kernel version. Status and fetch can be restarted after a
client interruption without submitting the kernel again. With an incomplete
job, fetch keeps any downloaded checkpoint and fails the completion check.
Use a new destination or preserve the prior download before retrying.
The runner accepts only a matching run receipt, dataset hash, Git commit
and configured model for a completed download. Check benchmark results and
backend failures in the report before interpreting a completed job.

The job starts llama.cpp on loopback within the kernel for the duration of
the experiment. It uses the same evaluator as the interactive client and
installs no Python dependencies. Set model and runtime options at preparation.
The available accelerator names and quotas depend on the account.

No Kaggle job has been submitted or fetched in this checkout. Staging is
covered by an offline integration test. [Official kernel CLI](https://github.com/Kaggle/kaggle-cli/blob/main/docs/kernels.md)
· [Kernel metadata](https://github.com/Kaggle/kaggle-cli/blob/main/docs/kernels_metadata.md)
· [Dataset CLI](https://github.com/Kaggle/kaggle-cli/blob/main/docs/datasets.md)
