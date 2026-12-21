# Bibliographic script and file interfaces

FORMINDEX is a script collection. Its local interfaces are the entry points
and files below. The Python helpers are shared within this checkout. Follow
the [workflow](../workflow.md) for environment setup and the
[manuscript build](../rendering.md) for the pinned renderer.

## Commands and files

| Entrypoint | Input and output |
| --- | --- |
| [`Verify_FORMIS_Sample.py`](../../Scripts/Verify_FORMIS_Sample.py) | Reads the retained BibTeX sample by default. `--sample PATH` selects another copy of the same fixture, since the check expects the retained sample's results. After checking types, topic assignments and JSON round trips, it prints a JSON summary. Encoding detection can print a message before the JSON. Optional `--figure PATH` writes the manuscript chart and creates its parent directory. |
| [`Read_in_FORMIS.py`](../../Scripts/Read_in_FORMIS.py) | Reads the fixed July 2024 BibTeX input under `Initial_Files/` and rewrites `Initial_Files/FORMIS_2024_July_Bibtex.json`. |
| [`Generate_Target_Bibliographies.py`](../../Scripts/Generate_Target_Bibliographies.py) | Reads the converted JSON and writes a JSON array for each matched target under `Targeted_Bibliographies/<term>/<term>_bibliography.json`. A record can occur in multiple files. |
| [`Visualize_FORMIS.py`](../../Scripts/Visualize_FORMIS.py) | Reads the full and targeted bibliography JSON files and writes charts and text under `Visualizations/`. When its optional location import succeeds, the map path fetches country polygons. |
| [`Keyword_Analysis.py`](../../Scripts/Keyword_Analysis.py) | Reads the full and targeted bibliography JSON files and writes location charts and a keyword-and-location text summary under `Visualizations/`. |
| [`Location_Analysis.py`](../../Scripts/Location_Analysis.py) | Resolves its input and output paths relative to the working directory, so run from `Scripts/`. Reads the full converted JSON and writes world maps under `Visualizations/`. The publication map fetches Natural Earth country polygons. |

Use a disposable checkout for commands that overwrite retained outputs. The
sample verifier uses only the retained sample and local dependencies.
Historical provider-specific integrations are catalogued in the
[documentation index](../README.md).

## Python helpers

| Function | Caller and data contract |
| --- | --- |
| [`load_bibtex(file_path)` and `process_bibtex(file_path, encoding="utf-8")`](../../Methods/FORMINDEX_Methods.py) | The loader checks that the input exists, detects an encoding and delegates to the FORMIS parser. The parser restarts from the beginning when a decoding attempt fails. It returns a list of dictionary records, each with `ref_type` and any parsed fields under lowercase keys. Values are text, including `year`. |
| [`export_to_json(records, file_path)`](../../Methods/FORMINDEX_Methods.py) | Writes UTF-8 JSON to the caller's path. The parent directory must exist. |
| [`load_formis_data(file_path)`](../../Scripts/Generate_Target_Bibliographies.py) | Reads UTF-8 JSON for target generation and returns the decoded value. A missing file returns `None` after printing a diagnostic. Malformed JSON raises the decoder's error. |
| [`generate_targeted_bibliographies(formis_data)` and `save_targeted_bibliographies(targeted_bibliographies, output_dir)`](../../Scripts/Generate_Target_Bibliographies.py) | The generator expects iterable records represented by dictionaries. It groups original records by configured case-insensitive substrings across string field values, once per matching target. The saver creates a directory and writes a UTF-8 JSON array for each supplied target. |
| [`verify(sample)`](../../Scripts/Verify_FORMIS_Sample.py) | Takes a `Path` to the sample and returns aggregate counts on success. It exercises the parsers and exporters in a temporary directory and raises an assertion error if the expected fixture results differ. |
| [`analyze_keywords(file_path)` and `analyze_locations(formis_data)`](../../Scripts/Keyword_Analysis.py) | The keyword analysis returns two counters, total and keyword-bearing record counts, and minimum, maximum and mean keywords per keyword-bearing record. The second counter uses the script's capitalization pattern. Location analysis counts the final comma-separated part of each populated address field. |
| [`generate_visualizations(bibtex_records, output_dir, prefix="")`](../../Scripts/Visualize_FORMIS.py) | Takes parsed record dictionaries and writes charts and topic text to the supplied directory, creating it if needed. The optional map call shares the network dependency listed above. |

The [workflow](../workflow.md) covers retained year strings, overlapping
topic counts and attribution for third-party exports.
