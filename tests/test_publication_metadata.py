"""Protect development metadata and the six retained generated summaries."""
import hashlib
import json
from datetime import date
from pathlib import Path
import tomllib
import unittest

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "LLM_Methods/Inputs_and_Outputs/Literature_ProSummary"
# Retained outputs at fbe3d662be87708d4f9e0a99e3878f80a7b3b870.
SUMMARIES = {
    "Camponotus": "5a6dc60efe8255ceda24b345e1906b421cdb97a7f31ba80f277e7d4c603f07c2",
    "Formica": "5bb003126777c251b699d0e0ce69db18b676893f8eaf23d7fb914d064074ffcb",
    "Messor": "34ad81853ae32b132f608b4f81a63f263ce563a779da0d1afebc8c054f3b5f79",
    "Monomorium": "641e5e0148534254ab93afba66c5798ed4f25df7e46ec2d27d01723bfa61f61d",
    "Myrmica": "0cdeabe5b9c0ef2bb42313181af475b865792d8c1fe4e1189697d61543a5d4ff",
    "Pheidole": "e14f02d8bd417ada633a76902e712ccaac70a7529ab5fd34820a457dcfdd986f",
}


class PublicationMetadataTests(unittest.TestCase):
    def test_development_calendar_version(self):
        with (ROOT / "pyproject.toml").open("rb") as stream:
            version = tomllib.load(stream)["project"]["version"]
        self.assertRegex(version, r"^\d{4}\.\d{2}\.\d{2}(?:\.[1-9]\d*)?$")
        date.fromisoformat(version[:10].replace(".", "-"))
        metadata = json.loads((ROOT / "codemeta.json").read_text(encoding="utf-8"))
        self.assertEqual(metadata["version"], version)
        archive = metadata["isBasedOn"]
        self.assertEqual(archive["version"], "0.1")
        self.assertEqual(archive["identifier"], "10.5281/zenodo.13927024")
        self.assertEqual(archive["datePublished"], "2024-10-14")
        self.assertNotEqual(metadata.get("identifier"), archive["identifier"])
        self.assertNotEqual(metadata.get("url"), archive["url"])

    def test_retained_summary_integrity(self):
        # Data values resembling Markdown links are preserved verbatim.
        for name, expected in SUMMARIES.items():
            path = ARCHIVE / f"{name}_bibliography_summary.md"
            with self.subTest(summary=name), path.open("rb") as stream:
                self.assertEqual(hashlib.file_digest(stream, "sha256").hexdigest(), expected)
