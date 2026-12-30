"""Regression tests for open-issue remediation round 2 (#22-#26)."""

import importlib.util
import os
import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
for path in (ROOT, ROOT / "LLM_Methods", ROOT / "Scripts"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

os.environ.setdefault("MPLBACKEND", "Agg")

if "geopandas" not in sys.modules:
    sys.modules["geopandas"] = types.ModuleType("geopandas")

import Scripts.Location_Analysis as location_module


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


summary_module = load_module("llm_write_summary_round2", ROOT / "LLM_Methods" / "2_llm_write_summary.py")
translate_module = load_module("llm_translate_summary_round2", ROOT / "LLM_Methods" / "3_translate_summary.py")


class ConfigImportTests(unittest.TestCase):
    def test_config_import_creates_no_directories(self):
        spec = importlib.util.spec_from_file_location(
            "config_import_check", ROOT / "LLM_Methods" / "config.py"
        )
        module = importlib.util.module_from_spec(spec)
        with mock.patch("os.makedirs") as makedirs:
            spec.loader.exec_module(module)
        makedirs.assert_not_called()

    def test_modules_import_without_api_key(self):
        env = os.environ.copy()
        env.pop("OPENAI_API_KEY", None)
        code = (
            "import sys; sys.path.insert(0, 'LLM_Methods'); "
            "import config, utils; "
            "import importlib.util; "
            "spec = importlib.util.spec_from_file_location('s', 'LLM_Methods/2_llm_write_summary.py'); "
            "m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); "
            "spec2 = importlib.util.spec_from_file_location('t', 'LLM_Methods/3_translate_summary.py'); "
            "m2 = importlib.util.module_from_spec(spec2); spec2.loader.exec_module(m2)"
        )
        result = subprocess.run(
            [sys.executable, "-c", code], cwd=ROOT, env=env,
            capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_summary_script_exits_nonzero_without_key(self):
        env = os.environ.copy()
        env.pop("OPENAI_API_KEY", None)
        result = subprocess.run(
            [sys.executable, str(ROOT / "LLM_Methods" / "2_llm_write_summary.py")],
            cwd=ROOT, env=env, capture_output=True, text=True,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("OPENAI_API_KEY", result.stderr + result.stdout)


class RealInputChunkingTests(unittest.TestCase):
    def test_committed_input_chunks_pass_the_guard(self):
        path = (
            ROOT / "LLM_Methods" / "Inputs_and_Outputs"
            / "Literature_ProSummary" / "Ant-plant symbioses_bibliography_summary.md"
        )
        content = path.read_text(encoding="utf-8")
        chunks = summary_module.build_summary_chunks(content)
        self.assertGreater(len(chunks), 1)
        for chunk in chunks:
            prompt = summary_module.SUMMARY_PROMPT_TEMPLATE.format(chunk=chunk)
            self.assertLessEqual(
                summary_module.num_tokens_from_string(prompt),
                summary_module.MAX_INPUT_TOKENS,
            )


def completed_reply(content):
    message = types.SimpleNamespace(content=content, refusal=None)
    choice = types.SimpleNamespace(finish_reason="stop", message=message)
    return types.SimpleNamespace(choices=[choice])


class SummaryFailureTests(unittest.TestCase):
    def test_failed_chunk_writes_no_output(self):
        client = mock.MagicMock()
        client.chat.completions.create.side_effect = [
            completed_reply("first summary"),
            RuntimeError("provider down"),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            infile = Path(tmp) / "in_summary.md"
            infile.write_text("content", encoding="utf-8")
            outdir = Path(tmp) / "out"
            with mock.patch.object(
                summary_module, "build_summary_chunks", return_value=["chunk one", "chunk two"]
            ):
                wrote = summary_module.process_file(str(infile), client, str(outdir))
            self.assertFalse(wrote)
            self.assertFalse((outdir / "in_summary.md").exists())
            self.assertFalse((outdir / "in_summary.md.tmp").exists())


class TranslationTests(unittest.TestCase):
    def _client(self):
        return mock.MagicMock()

    def test_existing_translation_is_skipped(self):
        with tempfile.TemporaryDirectory() as tmp:
            indir = Path(tmp) / "in"
            outdir = Path(tmp) / "out"
            indir.mkdir()
            (outdir / "Spanish").mkdir(parents=True)
            infile = indir / "x_bibliography_summary.md"
            infile.write_text("hello", encoding="utf-8")
            existing = outdir / "Spanish" / "translated_Spanish_x_bibliography_summary.md"
            existing.write_text("existing", encoding="utf-8")
            client = self._client()
            wrote = translate_module.process_literature_summary(
                str(infile), str(outdir), client, "Spanish"
            )
            self.assertFalse(wrote)
            client.chat.completions.create.assert_not_called()
            self.assertEqual(existing.read_text(encoding="utf-8"), "existing")

    def test_force_overwrites_existing_translation(self):
        with tempfile.TemporaryDirectory() as tmp:
            indir = Path(tmp) / "in"
            outdir = Path(tmp) / "out"
            indir.mkdir()
            (outdir / "Spanish").mkdir(parents=True)
            infile = indir / "x_bibliography_summary.md"
            infile.write_text("hello", encoding="utf-8")
            existing = outdir / "Spanish" / "translated_Spanish_x_bibliography_summary.md"
            existing.write_text("existing", encoding="utf-8")
            client = self._client()
            client.chat.completions.create.return_value = completed_reply("nuevo")
            wrote = translate_module.process_literature_summary(
                str(infile), str(outdir), client, "Spanish", force=True
            )
            self.assertTrue(wrote)
            self.assertEqual(existing.read_text(encoding="utf-8"), "nuevo")

    def test_failed_chunk_writes_no_translation(self):
        with tempfile.TemporaryDirectory() as tmp:
            indir = Path(tmp) / "in"
            outdir = Path(tmp) / "out"
            indir.mkdir()
            infile = indir / "x_bibliography_summary.md"
            infile.write_text("x" * 6000, encoding="utf-8")
            client = self._client()
            client.chat.completions.create.side_effect = [
                completed_reply("uno"),
                RuntimeError("provider down"),
            ]
            wrote = translate_module.process_literature_summary(
                str(infile), str(outdir), client, "Spanish"
            )
            self.assertFalse(wrote)
            output = outdir / "Spanish" / "translated_Spanish_x_bibliography_summary.md"
            self.assertFalse(output.exists())

    def test_rerun_with_existing_outputs_makes_no_api_calls(self):
        with tempfile.TemporaryDirectory() as tmp:
            indir = Path(tmp) / "in"
            outdir = Path(tmp) / "out"
            indir.mkdir()
            infile = indir / "x_bibliography_summary.md"
            infile.write_text("hello", encoding="utf-8")
            for language in translate_module.TARGET_LANGUAGES:
                lang_dir = outdir / language
                lang_dir.mkdir(parents=True)
                (lang_dir / f"translated_{language}_x_bibliography_summary.md").write_text(
                    "existing", encoding="utf-8"
                )
            client = self._client()
            with mock.patch.object(translate_module, "get_api_key", return_value="test-key"), \
                    mock.patch.object(translate_module, "OpenAI", return_value=client):
                translate_module.process_literature_summaries(str(indir), str(outdir), {})
            client.chat.completions.create.assert_not_called()


class HeatmapTests(unittest.TestCase):
    KNOWN = ["France", "Germany", "United States of America"]

    def test_aliases_aggregate_by_country(self):
        counts, unmatched, total = location_module.aggregate_country_counts(
            [
                {"address": "Paris, France"},
                {"address": "France"},
                {"address": "France"},
                {"address": "Nowhere, Atlantis"},
            ],
            self.KNOWN,
        )
        self.assertEqual(counts["France"], 3)
        self.assertEqual(total, 4)
        self.assertEqual(unmatched["Atlantis"], 1)

    def test_empty_input_produces_empty_map(self):
        with tempfile.TemporaryDirectory() as tmp:
            location_module.create_world_map_heatmap([], tmp)
            self.assertTrue(
                (Path(tmp) / "world_map_publications_heatmap.png").exists()
            )


if __name__ == "__main__":
    unittest.main()
