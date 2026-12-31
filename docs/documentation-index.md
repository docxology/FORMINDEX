# Documentation index — FORMINDEX

Complete index of tracked documentation for FORMINDEX at development version `2026.12.30`.

## Standard documentation

| Document | Purpose |
| --- | --- |
| [README.md](README.md) | Documentation front door |
| [documentation-index.md](documentation-index.md) | This complete index |
| [repository-standard.md](repository-standard.md) | docxology public-repository standard followed by this repository |
| [verification.md](verification.md) | Reproducible verification commands and evidence |
| [guides/getting-started.md](guides/getting-started.md) | Setup and offline sample check |
| [guides/testing.md](guides/testing.md) | Unit tests, fixture check, and CI |
| [guides/manuscript-rendering.md](guides/manuscript-rendering.md) | Standard offline render versus pinned Template build |
| [guides/versioning-and-releases.md](guides/versioning-and-releases.md) | Version alignment and release rules |
| [manuscript/README.md](manuscript/README.md) | Manuscript sources, section order, and build |
| [api/README.md](api/README.md) | Bibliographic script and file interfaces |
| [api/index.md](api/index.md) | Script and helper function index |
| [releases/v0.3.0.md](releases/v0.3.0.md) | v0.3.0 release notes and standard adoption |

## Project documentation

| Document | Purpose |
| --- | --- |
| [workflow.md](workflow.md) | Local sample verification, full-export scripts, LLM pipeline, attribution |
| [rendering.md](rendering.md) | Pinned Template manuscript PDF/HTML build |
| [roadmap.md](roadmap.md) | FORMIS community roadmap and task view |
| [manuscript/AGENTS.md](manuscript/AGENTS.md) | Manuscript editing rules and claim-ledger duties |
| [manuscript/config.yaml](manuscript/config.yaml) | Paper metadata, version, and ordered files |
| [manuscript/claim-ledger.yaml](manuscript/claim-ledger.yaml) | Quantitative sample claims tied to verifier artifacts |
| [manuscript/preamble.md](manuscript/preamble.md) | LaTeX preamble for the manuscript |
| [manuscript/references.bib](manuscript/references.bib) | BibTeX bibliography |

### Manuscript sections

- [Abstract](manuscript/00_abstract.md)
- [Introduction](manuscript/01_introduction.md)
- [Materials and methods](manuscript/02_methods.md)
- [Results](manuscript/03_results.md)
- [Discussion](manuscript/04_discussion.md)
- [Data and software availability](manuscript/05_availability.md)
- [References](manuscript/99_references.md)

## Retained provenance and outputs

| Location | Role |
| --- | --- |
| [Reports/](../Reports/FORMINDEX_10-08-2024.pdf) and [Reports/](../Reports/FORMINDEX_10_13_2024.pdf) | Dated October 2024 PDF reports |
| [Initial_Files/](../Initial_Files/FORMIS%202024%28July%29-Bibtext_316_sample.txt) | Retained FORMIS exports and the 316-record sample fixture |
| [Scripts/](../Scripts/Verify_FORMIS_Sample.py), [Methods/](../Methods/FORMINDEX_Methods.py) | Conversion, selection, and analysis code |
| [Targeted_Bibliographies/](../Targeted_Bibliographies/) and [Visualizations/](../Visualizations/) | Retained topic bibliographies and charts |
| [LLM_Methods/](../LLM_Methods/1_generate_pro-summaries.py), [Perplexity_Methods/](../Perplexity_Methods/Perplexity.py), [Prompts/](../Prompts/) | Historical provider-specific code, prompts, and outputs |

Root files: [README.md](../README.md), [CONTRIBUTING.md](../CONTRIBUTING.md), [AGENTS.md](../AGENTS.md), [CHANGELOG.md](../CHANGELOG.md), [CITATION.cff](../CITATION.cff), [LICENSE](../LICENSE), [pyproject.toml](../pyproject.toml), [requirements.txt](../requirements.txt).
