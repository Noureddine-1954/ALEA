# Third-party notices and publication scope

- **KaTeX 0.18.2.** The vendored JavaScript, CSS and WOFF2 fonts were verified
  against the upstream npm archive. The distribution’s MIT notice remains
  beside the files. [KaTeX](https://github.com/KaTeX/KaTeX) ·
  [Upstream notice](src/alea/web_assets/vendor/katex/LICENSE)
- **Tooling and graph dependencies.** Python packages and Wrangler are
  installed from their lockfiles. Their licenses are independent of ALEA’s
  proposed license. Runtime screenshots use system UI fonts and the
  vendored KaTeX font bundle. Python environments and the npm installation
  tree are excluded from publication.
- **Local inference.** `make run-local` can fetch uv, a Python runtime,
  Ollama and the selected public model from their upstream distributions.
  Qwen 3.5 4B is distributed under Apache 2.0.
  [uv](https://github.com/astral-sh/uv) ·
  [Ollama](https://github.com/ollama/ollama) ·
  [Qwen 3.5 4B model card](https://huggingface.co/Qwen/Qwen3.5-4B)
- **Course knowledge.** The published candidate includes provisional
  project notes and a curriculum mapping. Original course materials
  in private source directories remain excluded. Verify attribution,
  applicable permissions and the official syllabus before publication.
  [Course provenance](docs/knowledge.md)
- **Evaluation and academic assets.** The reference exercises, labels,
  logos, report, slides, selected captures and generated charts require
  their own provenance and redistribution approval. The screenshots
  illustrate the local workspace with scripted exercises and public
  figures. The repository includes no model weights. Groq and Cloudflare
  provide optional services with separate terms.

A recommended permissive release license for the original project code is
MIT. The owner and any other rights holders must approve its scope and
copyright attribution before adding a license. Project code licensing
does not grant permission to redistribute third-party course material,
evaluation content or branding.
[MIT license summary](https://choosealicense.com/licenses/mit/)
