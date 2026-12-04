# Deterministic mathematical graphs

Install the optional backend with `uv sync --locked --extra visualization`.
Headless PNG and SVG exports use Matplotlib with ALEA's fixed style. Rendering
accepts a v1.0 solution and does not need provider settings, inference, or RAG.
The solution, its result and its verification fields are immutable inputs.

## CLI

```sh
uv run --locked --extra visualization alea solve --demo normal --no-rag \
  --graphs --sample-graphs --graph-dir runs/normal \
  --graph-format png --graph-format svg --format json > normal.json

uv run --locked --extra visualization alea render-graphs normal.json \
  --sample-graphs --graph-dir runs/normal-replay --graph-format svg --format json

uv run --locked --extra visualization alea render-graphs observations.json \
  --observations --graph-dir runs/observations
```

Use `solve --graphs` to export after solving and `--no-graphs` to disable
export explicitly. Ordinary solve calls emit no files. An existing solution
may be a canonical JSON record or the CLI JSON envelope. Use
`--graph-dir` to select a directory and repeat `--graph-format` for both
formats. PNG is the default. Each batch uses ordered names such as
`graph-001-pdf.png`. An existing filename or symlink causes the batch to
fail. Use a different directory when rerendering. JSON output adds a
`graph_export` object with artifact paths, kinds, formats, provenance and
available mass annotations. A graph export failure has exit code 4 and
retains the mathematical result and status in solve output.

## Data and scope

| Source | Rendering behavior |
| --- | --- |
| Checked finite law in the solution | Plot a PMF and a right-continuous step CDF. Zero-mass image points have separate markers. Total probability follows the original law. |
| Checked rooted tree with detailed parameters | Reconstruct edges and label them with conditional weights. Label leaves with joint path masses and highlight selected leaves and their paths. |
| Supplied graph specification | Validate with the v1.0 codec and label supplied provenance. PDF, CDF and comparison samples without verified segment information are drawn as points. A supplied shaded region marks an interval on the graph without attributing a numerical mass. |
| Supplied histogram or convergence samples | Show bin counts, total count, or observed estimates by sample size. `--observations` identifies these data as observations declared by the user. |
| Explicit `--sample-graphs` | Sample supported continuous distributions from recorded, checked final parameters. Every sampling and mass tool must appear in the stored authorization list. |

Sampling supports continuous uniform, exponential, normal and piecewise
Bernstein laws. The display window is the finite support for uniform and
piecewise laws, [0,8/λ] for exponential, and [μ−4σ,μ+4σ] for normal.
For unbounded laws an interval request may expand the window. The
deterministic grid uses about 160 intervals per curve, split across
at most 32 pieces. Left and right limits are kept as separate segments
at density jumps. A highlighted interval uses the recorded authorized
probability. It is never estimated from the image. For infinite support,
the plot reports omitted mass when authorized computations can produce
it. A displayed window keeps the original probability scale.

Supplied graph coordinates can be structurally valid and still lack
mathematical provenance. Rendered artifacts label that distinction.
A serialized solution is a local record and has no cryptographic
authenticity guarantee. The renderer creates no simulation observations.
Its coordinate, input-size, graph-count and tree-size limits are
independent of the solver. Use a writable `MPLCONFIGDIR` if the usual
Matplotlib cache directory is unavailable. Byte reproducibility applies
within the same locked plotting environment.
