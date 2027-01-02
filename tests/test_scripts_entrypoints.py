"""Per-entrypoint regression tests for the FORMINDEX Scripts modules."""

import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import types
import unittest
from collections import Counter
from pathlib import Path
from unittest import mock

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
for path in (ROOT, ROOT / "LLM_Methods", ROOT / "Scripts"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

os.environ.setdefault("MPLBACKEND", "Agg")

if "geopandas" not in sys.modules:
    sys.modules["geopandas"] = types.ModuleType("geopandas")

import Scripts.Generate_Target_Bibliographies as target_module
import Scripts.Keyword_Analysis as keyword_module
import Scripts.Location_Analysis as location_module
import Scripts.Verify_FORMIS_Sample as verify_module
import Scripts.Visualize_FORMIS as visualize_module


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


read_module = load_module("read_in_formis_entry", ROOT / "Scripts" / "Read_in_FORMIS.py")


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


class ReadInFormisTests(unittest.TestCase):
    def test_main_exports_records(self):
        with tempfile.TemporaryDirectory() as tmp:
            initial = Path(tmp) / "Initial_Files"
            initial.mkdir()
            (initial / "FORMIS 2024(July)-Bibtex.txt").write_text(
                "@article{one,\nTitle = {Ants},\nYear = {1975} }\n"
                "@book{two,\nTitle = {Bees},\nYear = {1998} }\n",
                encoding="utf-8",
            )
            with mock.patch.object(read_module, "parent_dir", tmp):
                records = read_module.main()
            self.assertEqual(len(records), 2)
            exported = json.loads(
                (initial / "FORMIS_2024_July_Bibtex.json").read_text(encoding="utf-8")
            )
            self.assertEqual(exported, records)

    def test_main_missing_bibtex_raises(self):
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.object(read_module, "parent_dir", tmp):
                with self.assertRaises(FileNotFoundError):
                    read_module.main()


class GenerateTargetBibliographiesTests(unittest.TestCase):
    def test_load_formis_data_missing_returns_none(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertIsNone(target_module.load_formis_data(str(Path(tmp) / "missing.json")))

    def test_extract_terms_and_generate(self):
        entries = [
            {"title": "Formica foraging in Hawaii", "abstract": "Ant-plant networks"},
            {"title": "Dopamine and serotonin", "year": "2020"},
        ]
        self.assertEqual(
            target_module.extract_terms(entries[0]),
            {"Formica", "Foraging", "Hawaii", "Ant-plant"},
        )
        generated = target_module.generate_targeted_bibliographies(entries)
        self.assertEqual(len(generated["Formica"]), 1)
        self.assertEqual(len(generated["Dopamine"]), 1)

    def test_save_targeted_bibliographies(self):
        with tempfile.TemporaryDirectory() as tmp:
            target_module.save_targeted_bibliographies(
                {"Formica": [{"title": "Ants"}]}, tmp
            )
            output = Path(tmp) / "Formica" / "Formica_bibliography.json"
            self.assertTrue(output.exists())
            self.assertEqual(json.loads(output.read_text(encoding="utf-8")), [{"title": "Ants"}])

    def test_main_writes_targeted_bibliographies(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "Scripts").mkdir()
            write_json(
                root / "Initial_Files" / "FORMIS_2024_July_Bibtex.json",
                [{"title": "Formica colony"}],
            )
            with mock.patch.object(
                target_module, "__file__", str(root / "Scripts" / "Generate_Target_Bibliographies.py")
            ):
                self.assertEqual(target_module.main(), 0)
            output = root / "Targeted_Bibliographies" / "Formica" / "Formica_bibliography.json"
            self.assertTrue(output.exists())

    def test_cli_missing_input_exits_unsuccessfully(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            script = root / "Scripts" / "Generate_Target_Bibliographies.py"
            script.parent.mkdir()
            script.write_bytes(Path(target_module.__file__).read_bytes())

            result = subprocess.run(
                [sys.executable, str(script)],
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 1)
            self.assertIn("FORMIS_2024_July_Bibtex.json", result.stdout)
            self.assertFalse((root / "Targeted_Bibliographies").exists())


class KeywordAnalysisTests(unittest.TestCase):
    def test_process_paper_keywords(self):
        self.assertEqual(
            keyword_module.process_paper_keywords({"keywords": "Ant; Formica; "}),
            ["Ant", "Formica"],
        )
        self.assertEqual(keyword_module.process_paper_keywords({}), [])

    def test_is_species_case(self):
        self.assertTrue(keyword_module.is_species_case("Formica rufa"))
        self.assertFalse(keyword_module.is_species_case("foraging"))

    def test_analyze_keywords(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = write_json(
                Path(tmp) / "data.json",
                [
                    {"keywords": "Ant; Formica rufa"},
                    {"keywords": "Ant; Foraging"},
                    {"title": "No keywords"},
                ],
            )
            counter, species, total, with_kw, mn, mx, avg = keyword_module.analyze_keywords(str(path))
            self.assertEqual(counter["Ant"], 2)
            self.assertEqual(species["Formica rufa"], 1)
            self.assertEqual((total, with_kw, mn, mx), (3, 2, 2, 2))
            self.assertAlmostEqual(avg, 2.0)

    def test_analyze_keywords_missing_file_raises(self):
        with self.assertRaises(FileNotFoundError):
            keyword_module.analyze_keywords("/nonexistent/formis.json")

    def test_analyze_locations(self):
        counts = keyword_module.analyze_locations(
            [
                {"address": "Paris, France"},
                {"address": "Berlin, Germany"},
                {"address": "Lyon, France"},
                {"title": "No address"},
            ]
        )
        self.assertEqual(counts, Counter({"France": 2, "Germany": 1}))

    def test_analyze_and_visualize_writes_outputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = write_json(
                Path(tmp) / "data.json",
                [
                    {"keywords": "Ant; Formica rufa", "address": "Paris, France"},
                    {"keywords": "Foraging", "address": "Berlin, Germany"},
                ],
            )
            outdir = Path(tmp) / "out"
            keyword_module.analyze_and_visualize(str(path), str(outdir), "Test_")
            self.assertTrue((outdir / "Test_top_20_locations.png").exists())
            self.assertTrue((outdir / "Test_location_wordcloud.png").exists())
            report = (outdir / "Test_keyword_location_analysis.txt").read_text(encoding="utf-8")
            self.assertIn("Total number of papers: 2", report)
            self.assertIn("Percentage of papers with keywords: 100.00%", report)

    def test_analyze_and_visualize_empty_dataset(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = write_json(Path(tmp) / "empty.json", [])
            outdir = Path(tmp) / "out"
            keyword_module.analyze_and_visualize(str(path), str(outdir))
            report = (outdir / "keyword_location_analysis.txt").read_text(encoding="utf-8")
            self.assertIn("Percentage of papers with keywords: 0.00%", report)
            self.assertTrue((outdir / "top_20_locations.png").exists())


class VisualizeFormisTests(unittest.TestCase):
    RECORDS = [
        {
            "year": "2000",
            "journal": "Journal A",
            "author": "Alice and Bob",
            "address": "Paris, France",
            "ref_type": "article",
            "cited_by": "5",
            "title": "Ants",
            "abstract": "Ants forage together in colonies.",
        },
        {
            "year": "2001",
            "booktitle": "Book B",
            "author": "Bob and Carol",
            "address": "Berlin, Germany",
            "ref_type": "book",
            "cited_by": "2",
            "title": "Bees",
            "abstract": "Bees pollinate flowers in gardens.",
        },
    ]

    def test_extract_year(self):
        self.assertEqual(visualize_module.extract_year("1998(1997)"), 1998)
        self.assertIsNone(visualize_module.extract_year("n.d."))

    def test_load_json_data_missing_raises(self):
        with self.assertRaises(FileNotFoundError):
            visualize_module.load_json_data("/nonexistent/formis.json")

    def test_chart_writers_create_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            outdir = Path(tmp)
            visualize_module.create_stacked_area_chart(self.RECORDS, str(outdir), "T_")
            visualize_module.create_coauthorship_heatmap(self.RECORDS, str(outdir), "T_")
            visualize_module.create_ref_type_pie_chart(self.RECORDS, str(outdir), "T_")
            visualize_module.create_location_distribution(self.RECORDS, str(outdir), "T_")
            visualize_module.create_citations_scatter(self.RECORDS, str(outdir), "T_")
            for name in (
                "T_venue_evolution.png",
                "T_coauthorship_heatmap.png",
                "T_ref_type_distribution_pie.png",
                "T_location_distribution.png",
                "T_citations_scatter.png",
            ):
                self.assertTrue((outdir / name).exists(), name)

    def test_citations_scatter_skips_invalid_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            outdir = Path(tmp)
            visualize_module.create_citations_scatter(
                [{"year": "2000", "cited_by": "not-a-number"}], str(outdir), "T_"
            )
            self.assertFalse((outdir / "T_citations_scatter.png").exists())

    def test_generate_visualizations_orchestrates_outputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            outdir = Path(tmp)
            topics = [{"id": 1, "strength": 1.0, "words": ["ants", "colony"]}]
            with mock.patch.object(visualize_module, "create_time_series") as time_series, \
                    mock.patch.object(visualize_module, "create_word_cloud") as word_cloud, \
                    mock.patch.object(
                        visualize_module,
                        "perform_topic_modeling",
                        return_value=(topics, np.array([[0.9], [0.1]])),
                    ) as topic_modeling, \
                    mock.patch.object(visualize_module, "plot_top_entities") as top_entities, \
                    mock.patch.object(visualize_module, "create_histogram") as histogram, \
                    mock.patch.object(visualize_module, "create_stacked_area_chart") as stacked, \
                    mock.patch.object(visualize_module, "create_coauthorship_heatmap") as heatmap, \
                    mock.patch.object(visualize_module, "create_ref_type_pie_chart") as pie, \
                    mock.patch.object(visualize_module, "create_location_distribution") as locations, \
                    mock.patch.object(visualize_module, "create_citations_scatter") as scatter, \
                    mock.patch.object(visualize_module, "geopandas_available", False):
                visualize_module.generate_visualizations(self.RECORDS, str(outdir), "T_")
            time_series.assert_called_once()
            word_cloud.assert_called()
            topic_modeling.assert_called_once()
            top_entities.assert_called()
            histogram.assert_called_once()
            stacked.assert_called_once()
            heatmap.assert_called_once()
            pie.assert_called_once()
            locations.assert_called_once()
            scatter.assert_called_once()
            report = (outdir / "T_topics.txt").read_text(encoding="utf-8")
            self.assertIn("Topic 1", report)
            self.assertIn("Ants", report)

    def test_generate_visualizations_without_years(self):
        with tempfile.TemporaryDirectory() as tmp:
            outdir = Path(tmp)
            records = [{"title": "No year", "abstract": "Ants forage."}]
            topics = [{"id": 1, "strength": 1.0, "words": ["ants"]}]
            with mock.patch.object(visualize_module, "create_time_series") as time_series, \
                    mock.patch.object(visualize_module, "create_word_cloud"), \
                    mock.patch.object(
                        visualize_module,
                        "perform_topic_modeling",
                        return_value=(topics, np.array([[0.9]])),
                    ), \
                    mock.patch.object(visualize_module, "plot_top_entities"), \
                    mock.patch.object(visualize_module, "create_histogram"), \
                    mock.patch.object(visualize_module, "create_stacked_area_chart"), \
                    mock.patch.object(visualize_module, "create_coauthorship_heatmap"), \
                    mock.patch.object(visualize_module, "create_ref_type_pie_chart"), \
                    mock.patch.object(visualize_module, "create_location_distribution"), \
                    mock.patch.object(visualize_module, "create_citations_scatter"), \
                    mock.patch.object(visualize_module, "geopandas_available", False):
                visualize_module.generate_visualizations(records, str(outdir))
            time_series.assert_not_called()


class VerifySampleTests(unittest.TestCase):
    def test_verify_retained_sample(self):
        sample = ROOT / "Initial_Files" / "FORMIS 2024(July)-Bibtext_316_sample.txt"
        summary = verify_module.verify(sample)
        self.assertEqual(summary["sample_headers"], 317)
        self.assertEqual(summary["configured_targets"], 23)
        self.assertEqual(summary["nonempty_targets"], 15)

    def test_verify_rejects_bad_sample(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "bad.bib"
            bad.write_text("@article{one,\nTitle = {Ants},\nYear = {1975} }\n", encoding="utf-8")
            with self.assertRaises(AssertionError):
                verify_module.verify(bad)


class LocationAnalysisTests(unittest.TestCase):
    def test_load_json_data_missing_raises(self):
        with self.assertRaises(FileNotFoundError):
            location_module.load_json_data("/nonexistent/formis.json")

    def test_country_coordinates_include_known_countries(self):
        coords = location_module.get_country_coordinates()
        self.assertIn("France", coords)
        self.assertIn("Germany", coords)


if __name__ == "__main__":
    unittest.main()
