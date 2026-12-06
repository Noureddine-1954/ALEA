# Contributing

Use a Linux checkout with Python 3.11 or later, GNU Make and uv. Start with:

```sh
make setup
make run ARGS='--profile mock'
make test lint benchmark
```

The mock profile uses scripted plans with real mathematical calculations.
Keep provider credentials and private conversations out of fixtures. The
default CI workflow uses locked packages and no remote inference. In a clean
checkout, `python3 scripts/release_smoke.py` exercises the public launcher,
local web API, terminal and graph export.

For a mathematical tool, document the domain and applicability, register
its typed signature and add tests for exact values, boundaries and invalid
premises. For a course note, follow the [source workflow](docs/knowledge.md).
For evaluation changes, preserve the
[development and held-out split](data/evaluation/reference-v1/README.md) and
keep answer keys out of prompts and retrieval. Record measured results and
distinguish synthetic or scripted fixtures from provider runs.

For the Worker, install Node 24 and run from `gateway/`:

```sh
npm ci --no-audit
npm test
npm run build:check
```

The build is a Wrangler dry run. Changes to deployment, distribution
permissions or public artifacts require maintainer approval.
[Architecture](docs/architecture.md) · [Security](SECURITY.md)
