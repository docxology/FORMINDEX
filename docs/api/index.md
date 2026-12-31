# API index — FORMINDEX

Hand-maintained index of the script-collection interfaces for development version `2026.12.30`. FORMINDEX is not an importable Python package; the overview and file contracts are in [README.md](README.md), and the local workflow is in [../workflow.md](../workflow.md). Signatures and validation live in the linked files under [`Scripts/`](../../Scripts/Verify_FORMIS_Sample.py) and [`Methods/`](../../Methods/FORMINDEX_Methods.py).

## Command-line entry points

| Script | Signature / invocation | Output |
| --- | --- | --- |
| [`Scripts/Verify_FORMIS_Sample.py`](../../Scripts/Verify_FORMIS_Sample.py) | `python Scripts/Verify_FORMIS_Sample.py [--sample PATH] [--figure PATH]`; function `verify(sample: Path) -> dict` checks the retained 316-file fixture (317 records), topic subsets, and JSON round trips | JSON summary on stdout; optional record-type chart |
| [`Scripts/Read_in_FORMIS.py`](../../Scripts/Read_in_FORMIS.py) | `python Scripts/Read_in_FORMIS.py`; fixed `main()` | Rewrites `Initial_Files/FORMIS_2024_July_Bibtex.json` from the fixed July 2024 BibTeX export |
| [`Scripts/Generate_Target_Bibliographies.py`](../../Scripts/Generate_Target_Bibliographies.py) | `python Scripts/Generate_Target_Bibliographies.py`; `load_formis_data(file_path)`, `extract_terms(entry)`, `generate_targeted_bibliographies(formis_data)`, `save_targeted_bibliographies(targeted_bibliographies, output_dir)` | Writes `Targeted_Bibliographies/<term>/<term>_bibliography.json` for configured `TARGET_BIBLIOGRAPHIES` terms |
| [`Scripts/Visualize_FORMIS.py`](../../Scripts/Visualize_FORMIS.py) | `python Scripts/Visualize_FORMIS.py`; `generate_visualizations(bibtex_records, output_dir, prefix="")`, `create_stacked_area_chart`, `create_coauthorship_heatmap`, `create_ref_type_pie_chart`, `create_location_distribution`, `create_citations_scatter` | Charts and topic text under `Visualizations/` |
| [`Scripts/Keyword_Analysis.py`](../../Scripts/Keyword_Analysis.py) | `python Scripts/Keyword_Analysis.py`; `analyze_keywords(file_path)`, `analyze_locations(formis_data)`, `analyze_and_visualize(file_path, output_dir, prefix="")` | Location charts and keyword/location summary under `Visualizations/` |
| [`Scripts/Location_Analysis.py`](../../Scripts/Location_Analysis.py) | Run from `Scripts/`; `resolve_address_country(address, known_locations)`, `aggregate_country_counts(bibtex_records, known_locations)`, `create_world_map_heatmap`, `create_world_map_publications`, `main()` | World maps under `Visualizations/`; map steps fetch Natural Earth polygons and need `geopandas` |

## Shared helper functions

| Function | Location | Contract |
| --- | --- | --- |
| `load_bibtex(file_path)` | [Methods/FORMINDEX_Methods.py](../../Methods/FORMINDEX_Methods.py) | Checks input existence, detects encoding, and delegates to `process_bibtex`. |
| `process_bibtex(file_path, encoding='utf-8')` | [Methods/FORMINDEX_Methods.py](../../Methods/FORMINDEX_Methods.py) | Restarts on a decoding failure and returns a list of record dictionaries with `ref_type` and lowercase field keys; values remain text. |
| `_read_bibtex_records(lines)` | [Methods/FORMINDEX_Methods.py](../../Methods/FORMINDEX_Methods.py) | Line-oriented parser preserving multiline nested-brace field values; used by `process_bibtex`. |
| `export_to_json(records, file_path)` | [Methods/FORMINDEX_Methods.py](../../Methods/FORMINDEX_Methods.py) | Writes UTF-8 JSON; parent directory must exist. |
| `perform_topic_modeling(texts, n_topics=10, n_top_words=20)` | [Methods/FORMINDEX_Methods.py](../../Methods/FORMINDEX_Methods.py) | Returns topic word summaries and a document-topic distribution aligned to sorted topic labels. |
| `load_formis_data(file_path)` | [Scripts/Keyword_Analysis.py](../../Scripts/Keyword_Analysis.py), [Scripts/Visualize_FORMIS.py](../../Scripts/Visualize_FORMIS.py), [Scripts/Generate_Target_Bibliographies.py](../../Scripts/Generate_Target_Bibliographies.py) | Reads UTF-8 JSON and returns the decoded value; generation script prints a diagnostic and returns `None` for a missing file, malformed JSON raises. |

## Historical provider scripts

[`LLM_Methods/`](../../LLM_Methods/1_generate_pro-summaries.py) (`1_generate_pro-summaries.py`, `2_llm_write_summary.py`, `3_translate_summary.py`) and [`Perplexity_Methods/`](../../Perplexity_Methods/Perplexity.py) are historical provider integrations. They are not imported by the offline sample check or unit tests. The file `Perplexity_Methods/test_perplexity_api.py` is a manual live API check, not a unit test.
