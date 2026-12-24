"""Regression tests for the audit remediation issues (#15-#20)."""

import importlib.util
import os
import sys
import types
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
for path in (ROOT, ROOT / "LLM_Methods", ROOT / "Scripts"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

# Location_Analysis imports geopandas at module scope; stub it out so the
# pure address-resolution helpers can be tested without the geospatial stack.
if "geopandas" not in sys.modules:
    sys.modules["geopandas"] = types.ModuleType("geopandas")

os.environ.setdefault("OPENAI_API_KEY", "test-key")

from Methods.FORMINDEX_Methods import _read_bibtex_records, perform_topic_modeling
from Scripts.Location_Analysis import resolve_address_country


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


summary_module = load_module("llm_write_summary", ROOT / "LLM_Methods" / "2_llm_write_summary.py")


class MultilineBibtexTests(unittest.TestCase):
    def test_multiline_field_is_preserved(self):
        lines = (
            "@article{\n"
            "   Title = {Impact of temperature},\n"
            "   Abstract = {First paragraph.\n"
            "Second paragraph with {nested} braces.\n"
            "Third paragraph},\n"
            "   Year = {1988} }\n"
        ).splitlines(keepends=True)
        records = _read_bibtex_records(lines)
        self.assertEqual(len(records), 1)
        self.assertEqual(
            records[0]["abstract"],
            "First paragraph.\nSecond paragraph with {nested} braces.\nThird paragraph",
        )
        self.assertEqual(records[0]["year"], "1988")

    def test_unterminated_value_stops_at_next_field(self):
        lines = (
            "@article{\n"
            "   Abstract = {Unclosed text\n"
            "   Keywords = {ant; science},\n"
            "   Year = {2000} }\n"
        ).splitlines(keepends=True)
        records = _read_bibtex_records(lines)
        self.assertEqual(records[0]["abstract"], "Unclosed text")
        self.assertEqual(records[0]["keywords"], "ant; science")
        self.assertEqual(records[0]["year"], "2000")


class TopicAlignmentTests(unittest.TestCase):
    def test_topic_columns_follow_sorted_labels(self):
        texts = (
            ["apple banana orange " * 40] * 5
            + ["engine carburetor piston " * 40] * 5
        )
        topics, distribution = perform_topic_modeling(texts, n_topics=2)
        self.assertEqual(distribution.shape[1], 2)
        top_docs = set(distribution[:, 0].argsort()[-5:])
        if set(topics[0]["words"]) & {"apple", "banana", "orange"}:
            self.assertTrue(top_docs <= set(range(5)), top_docs)
        else:
            self.assertTrue(top_docs <= set(range(5, 10)), top_docs)

    def test_top_documents_only_use_records_with_abstracts(self):
        import numpy as np
        from Scripts.Visualize_FORMIS import select_top_documents

        all_records = [
            {"title": "With abstract A", "abstract": "text"},
            {"title": "No abstract", "abstract": ""},
            {"title": "With abstract B", "abstract": "text"},
        ]
        abstract_records = [record for record in all_records if record.get("abstract")]
        distribution = np.array([[0.9], [0.1]])
        titles = [title for title, _ in select_top_documents(distribution, 0, abstract_records, top_n=2)]
        self.assertEqual(titles, ["With abstract A", "With abstract B"])
        self.assertNotIn("No abstract", titles)


class CountryResolutionTests(unittest.TestCase):
    KNOWN = [
        "United States of America",
        "United Kingdom",
        "Brazil",
        "France",
        "Germany",
    ]

    def test_common_aliases_and_cities_resolve(self):
        self.assertEqual(resolve_address_country("Paris, France", self.KNOWN), "France")
        self.assertEqual(resolve_address_country("Oxford", self.KNOWN), "United Kingdom")
        self.assertEqual(resolve_address_country("Brasil", self.KNOWN), "Brazil")
        self.assertEqual(
            resolve_address_country("Department of Biology, USA", self.KNOWN),
            "United States of America",
        )

    def test_page_count_noise_is_not_matched(self):
        self.assertIsNone(resolve_address_country("251 p.", self.KNOWN))


class SummaryChunkingTests(unittest.TestCase):
    def test_long_input_covers_head_and_tail_within_limit(self):
        content = "alpha " * 20000 + "TAILMARKER" + " omega " * 20000
        chunks = summary_module.build_summary_chunks(content)
        self.assertGreater(len(chunks), 1)
        self.assertTrue(any("TAILMARKER" in chunk for chunk in chunks))
        for chunk in chunks:
            prompt = summary_module.SUMMARY_PROMPT_TEMPLATE.format(chunk=chunk)
            self.assertLessEqual(
                summary_module.num_tokens_from_string(prompt),
                summary_module.MAX_INPUT_TOKENS,
            )

    def test_output_path_matches_committed_name(self):
        self.assertEqual(
            summary_module.summary_output_path("/out", "/in/Ant-plant symbioses_bibliography_summary.md"),
            "/out/Ant-plant symbioses_bibliography_summary.md",
        )

    def test_existing_output_is_skipped(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            input_dir = Path(tmp) / "in"
            output_dir = Path(tmp) / "out"
            input_dir.mkdir()
            output_dir.mkdir()
            (input_dir / "x_summary.md").write_text("input", encoding="utf-8")
            (output_dir / "x_summary.md").write_text("already", encoding="utf-8")
            with mock.patch.object(summary_module, "OpenAI"), \
                    mock.patch.object(summary_module, "get_api_key", return_value="test-key"), \
                    mock.patch.object(summary_module, "process_file") as process_file:
                summary_module.process_summaries(str(input_dir), str(output_dir), {})
            process_file.assert_not_called()


class LlmBootstrapTests(unittest.TestCase):
    def test_no_venv_bootstrap_functions(self):
        self.assertFalse(hasattr(summary_module, "create_venv_if_needed"))
        translate = load_module("llm_translate_summary", ROOT / "LLM_Methods" / "3_translate_summary.py")
        self.assertFalse(hasattr(translate, "create_venv_if_needed"))

    def test_generate_llm_response_uses_imported_client(self):
        import utils

        client = mock.MagicMock()
        client.chat.completions.create.return_value.choices = [
            mock.Mock(message=mock.Mock(content=" ok "))
        ]
        client.chat.completions.create.return_value.usage.total_tokens = 3
        with mock.patch.object(utils, "OpenAI", return_value=client):
            text, tokens = utils.generate_llm_response(
                "hello", {"api_key": "k", "target_language": "Spanish"}
            )
        self.assertEqual(text, "ok")
        self.assertEqual(tokens, 3)


if __name__ == "__main__":
    unittest.main()
