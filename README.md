# ALEA

Agent Logique d’Évaluation de l’Aléatoire, an academic probability project at ENSA Khouribga.
Milestone M0 provides a package and a local configuration check.

## Run the foundation checks

From the repository root, use Python 3.11 or newer and uv.
Run `make install` to install the project and its locked development tools.
For an offline install with cached packages, use `UV_OFFLINE=1 make install`.
Run `make help` to list the Make targets and see ALEA's commands, flags and an example.

```sh
make run
make run ARGS="--profile mock --format json"
make lint-strict
uv run --locked --offline pytest
uv run --locked --offline ruff check .
```

`make lint-strict` checks `src` and `tests` with strict mypy and Flake8.
`make clean` removes build outputs, coverage data, tool caches and Python
bytecode caches under `src` and `tests`. It keeps the virtual environment.

A successful configuration check exits 0 and writes a summary to stdout. Invalid input or
configuration exits 2 with a diagnostic on stderr.

## Configure a run

[config/default.toml](config/default.toml) lists every setting. Precedence, from
lowest to highest, is built-in defaults, base TOML, selected profile TOML,
environment, then CLI. To change a single value, override just its key.

| Setting | How to select it |
| --- | --- |
| Base file | `--config FILE` overrides `ALEA_CONFIG`. The default lookup is `config/default.toml` in the working directory. An explicitly selected file must exist. |
| Profile | `--profile NAME` overrides `ALEA_PROFILE`, then the base file's top-level `profile`. The default is `mock`. Profile tables are loaded from `profiles/NAME.toml` beside the base file. A built-in mock profile is available for a standalone installation. |
| Any TOML setting | `ALEA_<SECTION>__<KEY>` in uppercase, e.g. `ALEA_APP__LANGUAGE=en`. Use raw strings, decimal numbers, and `true` or `false` for booleans. |
| CLI overrides | Repeat `--set section.key value`. The last value for a key wins. `--format text` or `--format json` takes priority over `--set app.output_format`. |

Relative course, dataset, output and local model paths use the **base file's
directory** across all override layers. When running with built-in defaults
alone, paths use the working directory. Checking settings does not open these
paths or create them. Custom profiles follow the same TOML section layout as the
base file.

`model.api_key_env` holds the name of a credential variable. Keep the credential
in the process environment. The configuration check needs no credentials and
performs no inference or network requests. Configuration for later milestones
is available under `model`, `rag`, `agent`, `math`, `evaluation`, `remote`
and `theme`.

The [decision log](docs/decisions.md) records the course format and remaining
milestones.
