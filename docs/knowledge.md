# Course ingestion and provenance

ALEA defaults to the knowledge directory. The current corpus contains 61
provisional notes and no supplied professor documents. The compatibility path
knowledge/cours.md still opens the provisional file. Recursive indexing
skips that symlink.

| Directory | Contents |
| --- | --- |
| sources | Original materials supplied with authorization. Preserve the original bytes. This directory is excluded from indexing and its contents are ignored by Git. |
| course | Structured concepts transcribed from authorized originals. |
| exercises | Authorized worked examples and corrections. Give each worked concept a unique heading ID. |
| supplementary | ALEA-authored provisional explanations and additional mathematical material. |

Place originals in sources and record their filenames and SHA-256 hashes in
the local conversion record. Review the authorization for copying, indexing,
and sending any derived context to an inference provider independently.
Convert only the material covered by that authorization. Scans and PDFs are
never interpreted as Markdown. Preserve the professor's original page
number or slide identifier even if it differs from the PDF viewer index.

Use level-two headings in the form `## CONCEPT-ID — Title`. Each section
starts with the metadata below. Put definitions, parameter meanings, a
worked example and an applicability counterexample in the body. For a source
already associated with a tool, replace or move the provisional section with
the same ID. Duplicate IDs fail corpus validation.

```text
- Source: Authorized course citation
- Verification: verified
- Document: Original filename from sources
- Page: Original page or slide
- Applicability: Mathematical premises
- Formula: Course notation and formula
- Related: RELATED-CONCEPT-ID
- Tools: Registered tool identifiers
```

Only mark a section verified after manual reconciliation against the original
document. ALEA requires the document and page for that status and includes
them in answer provenance. The tool registry remains the execution allowlist.
Test each reconciled ID with `alea coverage --format json` and review
contradictory definitions or conventions with the maintainer before use.
Keep benchmark questions and labels under data/evaluation.

Retrieval considers matching notes first and applies a configurable
`rag.verified_boost` to relevant verified notes. It rebuilds the index on
each request. The fingerprint hashes sorted relative Markdown paths and
exact file bytes, so moving or editing a note changes the fingerprint.
