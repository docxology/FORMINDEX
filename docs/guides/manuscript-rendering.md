# Manuscript rendering

## Sources

The manuscript lives in `docs/manuscript/`:

- `config.yaml` — paper metadata (`paper.title`, `paper.version = "2026.12.30"`), authors, publication block, and ordered `files`
- `references.bib` — bibliography
- `00_abstract.md`, `01_introduction.md`, `02_methods.md`, `03_results.md`, `04_discussion.md`, `05_availability.md`, `99_references.md`
- `claim-ledger.yaml` — quantitative claims tied to verifier artifacts
- `preamble.md` — LaTeX preamble for the pinned Template build
- `figures/` — figure location and staging notes

All seven listed sections are placeholder-free and validated offline.

## Standard offline render

The helper script requires PyYAML in the Python environment:

```bash
python Scripts/render_manuscript.py --root . --validate-only
python Scripts/render_manuscript.py --root . --formats md,html --output-dir output/manuscript
python Scripts/render_manuscript.py --root . --check
```

Rendered output belongs under `output/manuscript/` (ignored) with a deterministic `render_manifest.json` of SHA-256 digests. Never hand-edit rendered outputs.

## Full Template PDF/HTML build

The pinned Template build with Pandoc, pandoc-crossref, XeLaTeX, BibTeX, and Poppler is documented in [../rendering.md](../rendering.md). It stages the sample chart into an isolated worktree and validates the combined PDF and HTML editions. That build is separate from and does not replace the offline standard render.
