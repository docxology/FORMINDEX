# Local bibliographic workflow

## Verify the retained sample

Use Python 3.12 or newer in an isolated environment. The shared methods
import the plotting and text-analysis libraries even for parsing. Install
these before running the offline check.

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python Scripts/Verify_FORMIS_Sample.py
```

The verifier uses the tracked sample in `Initial_Files/`, checks record
types, topic memberships and the `Art` substring artifact, and checks
exact JSON round trips with the existing exporters in a temporary directory.
The receipt contains aggregate counts. Use `--sample PATH` for another
copy of the same fixture, and `--figure PATH` to write the manuscript chart.

## Work with the full export

Use a disposable copy when regenerating the retained artifacts. The
following scripts have fixed paths rather than flags. Run them with the same
Python environment used for the sample check above.

The retained full JSON in `Initial_Files/` and the derived JSON files in
`Targeted_Bibliographies/` are historical exports. Their year strings may
include an extra closing brace and space. To work with normalized years,
run `python Scripts/Read_in_FORMIS.py` and then
`python Scripts/Generate_Target_Bibliographies.py` in the disposable copy.

| Script | Input and behavior |
| --- | --- |
| [Read_in_FORMIS.py](../Scripts/Read_in_FORMIS.py) | Reads the full BibTeX input with the invoking Python and writes the sibling `FORMIS_2024_July_Bibtex.json`. |
| [Generate_Target_Bibliographies.py](../Scripts/Generate_Target_Bibliographies.py) | Reads the converted JSON and writes `Targeted_Bibliographies/<term>/<term>_bibliography.json` for each matched term. Edit `TARGET_BIBLIOGRAPHIES` to change the list. Multiple membership and substring collisions are possible. |
| [Visualize_FORMIS.py](../Scripts/Visualize_FORMIS.py) | Reads the full and targeted JSONs and writes per-topic outputs under `Visualizations/`. Set `MPLBACKEND=Agg` in a headless session. If the optional location import succeeds, the map step fetches country polygons. |
| [Keyword_Analysis.py](../Scripts/Keyword_Analysis.py) | Reads the same full and targeted JSONs and writes location charts and a keyword-and-location text summary under `Visualizations/`. |
| [Location_Analysis.py](../Scripts/Location_Analysis.py) | Run from `Scripts/` so its relative paths resolve. Imports additional `geopandas`. Its publication map downloads Natural Earth country polygons. Keep this step separate from offline verification. |

Historical model scripts and their committed outputs remain under
`LLM_Methods/` and `Perplexity_Methods/`. The filename
`Perplexity_Methods/test_perplexity_api.py` denotes a manual live provider
request. The local sample check requires neither provider dependencies nor a
credential. The 2024 report also documents the use of NotebookLM to create
audio from selected bibliographies.

## Run the LLM pipeline

The LLM scripts do not create a virtual environment or install packages.
Provision a single environment before running them:

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt -r LLM_Methods/requirements.txt
export OPENAI_API_KEY=...
python LLM_Methods/2_llm_write_summary.py
python LLM_Methods/3_translate_summary.py
```

Existing outputs in `LLM_Methods/Inputs_and_Outputs/LLM_Written_Summary/` and
`LLM_Methods/Inputs_and_Outputs/Translated_Summaries/` are skipped, so
re-running only processes new inputs. Pass `--force` to
`3_translate_summary.py` to overwrite existing translations. Each script reports
written, skipped and failed outputs and exits with status 1 for missing or
empty input sets, setup errors or any failed output. Completed files remain
available. A failed chunk leaves its output unwritten and preserves a previous
translation on a failed forced refresh. Repeat `--force` to retry that refresh.
A batch with only existing outputs still requires credentials and a writable
output directory. After setup, it succeeds without sending provider requests.

Each chunk needs a normal stop (`finish_reason="stop"`), no refusal and
nonblank text. A length cutoff, content filter, tool call, missing stop
reason or explicit refusal fails the output even when the reply contains
text. The scripts preserve surrounding whitespace in successful replies.
A normal stop cannot establish accuracy or completeness. Check older
outputs for blank or partial text before relying on them. An ordinary
retry skips existing files, including any retained translation. A forced
retry requests **all** translations again and can incur new charges.

The summary script limits each formatted user message to **7,000 tokens
under `cl100k_base`**. It subtracts the empty template cost from the chunk
budget, then recounts the instructions and chunk together before sending.
The overlap of up to 1,000 tokens may shrink to keep whole Unicode code
points and stay within the local budget. If one new character cannot fit
even without overlap, that file fails before its first request.

The pinned tokenizer maps `gpt-4o-mini` to `o200k_base`. The script reports
that mapping by name and uses the existing `cl100k_base` vocabulary for
its local check. The count excludes chat framing and cannot establish
the provider's token usage or context limit. Translations split input at
3,000 characters. Both scripts request at most 1,000 output tokens per
chunk. Repeated cutoffs may require smaller inputs before retrying.

## Attribution and reuse

The July 2024 FORMIS records are third-party bibliographic material. The
FORMINDEX code license does not grant rights to underlying article text,
abstracts or other exported material. Keep raw exports as received, credit
FORMIS and the relevant publications, and check source reuse terms before
redistributing records. Retain the [dated reports](../Reports/) and their
[Zenodo archive](https://doi.org/10.5281/zenodo.13927024) as provenance.
