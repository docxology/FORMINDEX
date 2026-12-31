# FORMINDEX manuscript

This edition documents the local workflow from Daniel Ari Friedman's October
2024 reports and adds a reproducible audit of the retained sample. The
[archived reports](../../Reports/) and [software attribution](../../CITATION.cff)
retain their original form.

1. [Abstract](00_abstract.md)
2. [Introduction](01_introduction.md)
3. [Materials and methods](02_methods.md)
4. [Results](03_results.md)
5. [Discussion](04_discussion.md)
6. [Data and software availability](05_availability.md)
7. [References](99_references.md)

See the [configuration](config.yaml), [preamble](preamble.md),
[bibliography](references.bib) and [rendering instructions](../rendering.md).


## Repository-standard configuration

`config.yaml` declares `paper.version: "2026.12.30"` and lists the seven placeholder-free sections in order (abstract through references). `Scripts/render_manuscript.py` validates and renders these offline to `output/manuscript/` with a deterministic SHA-256 manifest; see [../guides/manuscript-rendering.md](../guides/manuscript-rendering.md). The pinned Template build remains documented in [../rendering.md](../rendering.md). Figure staging notes are in [figures/README.md](figures/README.md).
