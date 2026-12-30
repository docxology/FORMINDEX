"""Offline CLI regressions with synthetic inputs, tokenizer and provider."""

import importlib.util
import io
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

import tiktoken

METHODS = Path(__file__).resolve().parents[1] / "LLM_Methods"
SUMMARY = "2_llm_write_summary.py"
TRANSLATE = "3_translate_summary.py"
SOURCE = "example_bibliography_summary.md"
BATCHES = (
    (SUMMARY, "Literature_ProSummary", "LLM_Written_Summary"),
    (TRANSLATE, "LLM_Written_Summary", "Translated_Summaries"),
)

# Stand-ins live only in the temporary script directory. No installed provider,
# tokenizer cache, checkout-local key file or user environment is consulted.
PROVIDER = """
import os
from types import SimpleNamespace

class OpenAI:
    def __init__(self, api_key):
        self.chat = SimpleNamespace(completions=self)

    def create(self, *, messages, **kwargs):
        prompt = messages[0]["content"]
        if "FAIL_ALL" in prompt or ("FAIL_ONE" in prompt and "to French." in prompt):
            raise RuntimeError("offline provider failure")
        blank = "BLANK_ALL" in prompt or ("BLANK_ONE" in prompt and "to French." in prompt)
        content = "   " if blank else "synthetic output"
        reason = "stop"
        refusal = None
        if prompt.endswith("SECOND_CHUNK"):
            content = "synthetic tail"
            fault = os.environ.get("SYNTHETIC_FAILURE")
            if fault and (prompt.startswith("Summarize ") or "to French." in prompt):
                content = "nonblank partial text"
                if fault == "refusal":
                    refusal = "synthetic refusal details"
                else:
                    reason = fault
        message = SimpleNamespace(content=content, refusal=refusal)
        choice = SimpleNamespace(message=message, finish_reason=reason)
        return SimpleNamespace(choices=[choice])
"""

TOKENIZER = """
class Encoding:
    calls = 0

    def encode(self, text):
        return list(text)

    def decode_with_offsets(self, tokens):
        return self.decode(tokens), list(range(len(tokens)))

    def decode(self, tokens, errors="strict"):
        self.calls += 1
        if self.calls > 50:
            raise AssertionError("chunker did not advance")
        return "".join(tokens)

def get_encoding(name):
    return Encoding()

def encoding_name_for_model(model):
    return {"gpt-4o-mini": "o200k_base"}[model]
"""

INCOMPLETE_REPLIES = (
    ("length", "incomplete text (length)"),
    ("content_filter", "incomplete text (content_filter)"),
    ("refusal", "Provider refused the request"),
)


class OfflineBatchTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.methods = Path(tmp.name) / "LLM_Methods"
        self.methods.mkdir()
        self.data = self.methods / "Inputs_and_Outputs"
        for filename in (SUMMARY, TRANSLATE, "config.py", "utils.py"):
            shutil.copyfile(METHODS / filename, self.methods / filename)
        (self.methods / "openai.py").write_text(PROVIDER, encoding="utf-8")
        (self.methods / "tiktoken.py").write_text(TOKENIZER, encoding="utf-8")
        (self.methods / "dotenv.py").write_text("def load_dotenv(): pass\n", encoding="utf-8")

    def run_python(self, *args, failure=""):
        return subprocess.run(
            [sys.executable, "-S", *args], cwd=self.methods,
            env={"OPENAI_API_KEY": "synthetic", "SYNTHETIC_FAILURE": failure},
            capture_output=True, text=True, timeout=10,
        )

    def test_missing_or_unmatched_input_is_an_error(self):
        for script, source, _ in BATCHES:
            with self.subTest(script=script):
                directory = self.data / source
                result = self.run_python(script)
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertIn("Input directory not found", result.stderr)
                self.assertFalse(directory.exists())
                directory.mkdir(parents=True)
                (directory / "ignored.txt").write_text("ignored", encoding="utf-8")
                result = self.run_python(script)
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertIn("No ", result.stderr)

    def test_empty_files_do_not_publish_blank_outputs(self):
        for script, source, output in BATCHES:
            with self.subTest(script=script):
                directory = self.data / source
                directory.mkdir(parents=True, exist_ok=True)
                (directory / SOURCE).write_text("", encoding="utf-8")
                result = self.run_python(script)
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertIn("No content to", result.stderr)
                self.assertFalse(list((self.data / output).rglob("*.md*")))

    def test_all_chunks_fail_without_publishing_or_claiming_success(self):
        for script, source, output in BATCHES:
            with self.subTest(script=script):
                directory = self.data / source
                directory.mkdir(parents=True, exist_ok=True)
                (directory / SOURCE).write_text("FAIL_ALL " * 1000, encoding="utf-8")
                result = self.run_python(script)
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertIn("offline provider failure", result.stderr)
                self.assertRegex(result.stderr, r"0 written, 0 skipped, [1-9]\d* failed")
                self.assertNotIn("completed successfully", result.stderr)
                self.assertFalse(list((self.data / output).rglob("*.md*")))

    def test_summary_retains_successes_and_skips_existing_files_on_retry(self):
        source = self.data / "Literature_ProSummary"
        source.mkdir(parents=True)
        (source / SOURCE).write_text("ok", encoding="utf-8")
        bad = source / "failed.md"
        bad.write_text("FAIL_ALL", encoding="utf-8")
        result = self.run_python(SUMMARY)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("1 written, 0 skipped, 1 failed", result.stderr)
        bad.write_text("ok", encoding="utf-8")
        retry = self.run_python(SUMMARY)
        self.assertEqual(retry.returncode, 0, retry.stderr)
        self.assertIn("1 written, 1 skipped, 0 failed", retry.stderr)
        cached = self.run_python(SUMMARY)
        self.assertEqual(cached.returncode, 0, cached.stderr)
        self.assertIn("0 written, 2 skipped, 0 failed", cached.stderr)

    def test_one_language_failure_and_failed_force_preserve_existing_output(self):
        source = self.data / "LLM_Written_Summary"
        source.mkdir(parents=True)
        input_file = source / SOURCE
        input_file.write_text("FAIL_ONE", encoding="utf-8")
        result = self.run_python(TRANSLATE)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertRegex(result.stderr, r"[1-9]\d* written, 0 skipped, 1 failed")
        french = self.data / "Translated_Summaries" / "French" / f"translated_French_{SOURCE}"
        self.assertFalse(french.exists())
        french.parent.mkdir(exist_ok=True)
        french.write_text("retained", encoding="utf-8")
        skipped = self.run_python(TRANSLATE)
        self.assertEqual(skipped.returncode, 0, skipped.stderr)
        self.assertRegex(skipped.stderr, r"0 written, [1-9]\d* skipped, 0 failed")
        forced = self.run_python(TRANSLATE, "--force")
        self.assertEqual(forced.returncode, 1, forced.stderr)
        self.assertEqual(french.read_text(encoding="utf-8"), "retained")

    def test_blank_replies_fail_the_batch_and_retry_writes_every_output(self):
        for script, source, output in BATCHES:
            with self.subTest(script=script):
                count = 1 if script == SUMMARY else 19
                directory = self.data / source
                directory.mkdir(parents=True, exist_ok=True)
                src = directory / SOURCE
                src.write_text("BLANK_ALL", encoding="utf-8")
                bad = self.run_python(script)
                self.assertEqual(bad.returncode, 1, bad.stderr)
                self.assertIn(f"0 written, 0 skipped, {count} failed", bad.stderr)
                self.assertIn("blank or non-text content", bad.stderr)
                self.assertFalse(list((self.data / output).rglob("*.md*")))
                src.write_text("retry", encoding="utf-8")
                good = self.run_python(script)
                self.assertEqual(good.returncode, 0, good.stderr)
                self.assertIn(f"{count} written, 0 skipped, 0 failed", good.stderr)
                self.assertEqual(len(list((self.data / output).rglob("*.md"))), count)

    def test_force_keeps_prior_translation_when_only_the_second_reply_is_blank(self):
        source = self.data / "LLM_Written_Summary"
        source.mkdir(parents=True)
        (source / SOURCE).write_text("x" * 3000 + "BLANK_ONE", encoding="utf-8")
        dest = self.data / "Translated_Summaries" / "French" / f"translated_French_{SOURCE}"
        dest.parent.mkdir(parents=True)
        dest.write_bytes(b"retained\r\n")
        result = self.run_python(TRANSLATE, "--force")
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("18 written, 0 skipped, 1 failed", result.stderr)
        self.assertIn("Error translating chunk 2 for French", result.stderr)
        self.assertEqual(dest.read_bytes(), b"retained\r\n")
        self.assertFalse(dest.with_suffix(".md.tmp").exists())

    def assert_second_chunk_failed(self, result, diagnostic, written):
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn(f"{written} written, 0 skipped, 1 failed", result.stderr)
        self.assertIn("chunk(s) [2] failed", result.stderr)
        self.assertIn(diagnostic, result.stderr)
        self.assertNotIn("synthetic refusal details", result.stderr)
        self.assertNotIn("nonblank partial text", result.stderr)

    def test_summary_rejects_incomplete_second_reply_then_retries(self):
        source = self.data / "Literature_ProSummary"
        source.mkdir(parents=True)
        (source / SOURCE).write_text("x" * 7000 + "SECOND_CHUNK", encoding="utf-8")
        out = self.data / "LLM_Written_Summary"
        for fault, diagnostic in INCOMPLETE_REPLIES:
            with self.subTest(fault=fault):
                failed = self.run_python(SUMMARY, failure=fault)
                self.assert_second_chunk_failed(failed, diagnostic, 0)
                self.assertIn("Error processing chunk 2", failed.stderr)
                self.assertEqual(list(out.iterdir()), [])
        retry = self.run_python(SUMMARY)
        self.assertEqual(retry.returncode, 0, retry.stderr)
        self.assertIn("1 written, 0 skipped, 0 failed", retry.stderr)
        self.assertEqual((out / SOURCE).read_bytes(), b"synthetic output\n\nsynthetic tail")

    def translation_with_two_chunks(self):
        source = self.data / "LLM_Written_Summary"
        source.mkdir(parents=True)
        (source / SOURCE).write_text("x" * 3000 + "SECOND_CHUNK", encoding="utf-8")
        return self.data / "Translated_Summaries" / "French" / f"translated_French_{SOURCE}"

    def test_translation_retries_only_the_missing_language_after_cutoff(self):
        dest = self.translation_with_two_chunks()
        failed = self.run_python(TRANSLATE, failure="length")
        self.assert_second_chunk_failed(failed, "incomplete text (length)", 18)
        self.assertFalse(dest.exists())
        self.assertFalse(dest.with_suffix(".md.tmp").exists())
        retry = self.run_python(TRANSLATE)
        self.assertEqual(retry.returncode, 0, retry.stderr)
        self.assertIn("1 written, 18 skipped, 0 failed", retry.stderr)
        self.assertEqual(dest.read_bytes(), b"synthetic output\nsynthetic tail")

    def test_force_preserves_translation_after_incomplete_second_reply_until_retry(self):
        dest = self.translation_with_two_chunks()
        dest.parent.mkdir(parents=True)
        old = "déjà traduit\r\n".encode()
        dest.write_bytes(old)
        for fault, diagnostic in INCOMPLETE_REPLIES:
            with self.subTest(fault=fault):
                failed = self.run_python(TRANSLATE, "--force", failure=fault)
                self.assert_second_chunk_failed(failed, diagnostic, 18)
                self.assertIn("Error translating chunk 2 for French", failed.stderr)
                self.assertEqual(dest.read_bytes(), old)
                self.assertFalse(dest.with_suffix(".md.tmp").exists())
        skipped = self.run_python(TRANSLATE)
        self.assertEqual(skipped.returncode, 0, skipped.stderr)
        self.assertIn("0 written, 19 skipped, 0 failed", skipped.stderr)
        self.assertEqual(dest.read_bytes(), old)
        retry = self.run_python(TRANSLATE, "--force")
        self.assertEqual(retry.returncode, 0, retry.stderr)
        self.assertIn("19 written, 0 skipped, 0 failed", retry.stderr)
        self.assertEqual(dest.read_bytes(), b"synthetic output\nsynthetic tail")

    def test_blocked_output_directory_is_an_error(self):
        for script, source, output in BATCHES:
            with self.subTest(script=script):
                directory = self.data / source
                directory.mkdir(parents=True)
                (directory / SOURCE).write_text("ok", encoding="utf-8")
                blocked = self.data / output
                blocked.write_text("retained", encoding="utf-8")
                result = self.run_python(script)
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertEqual(blocked.read_text(encoding="utf-8"), "retained")
                blocked.unlink()  # The next batch uses this path as its input directory.

    def test_space_in_overlap_and_final_window_advance_without_losing_text(self):
        for text in ("x " * 8 + "y" * 100, "abcdefghij", "abc", "x" * 71, ""):
            with self.subTest(length=len(text)):
                result = self.run_python(
                    "-c", "import config,json,sys; print(json.dumps(config.chunk_text(sys.argv[1], 10, 4, 'test')))",
                    text,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                chunks = json.loads(result.stdout)
                self.assertTrue(all(0 < len(chunk) <= 10 for chunk in chunks))
                self.assertEqual("".join(chunk[4:] if i else chunk for i, chunk in enumerate(chunks)), text)
                if len(text) <= 10:
                    self.assertEqual(chunks, [text] if text else [])

    def test_invalid_chunk_parameters_fail_instead_of_looping(self):
        for size, overlap in ((0, 0), (10, -1), (10, 10), (10, 11)):
            with self.subTest(size=size, overlap=overlap):
                result = self.run_python(
                    "-c", f"import config; config.chunk_text('abc', {size}, {overlap}, 'test')",
                )
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("ValueError", result.stderr)


def load_script(filename):
    spec = importlib.util.spec_from_file_location(Path(filename).stem, METHODS / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def reply(content):
    message = SimpleNamespace(content=content, refusal=None)
    return SimpleNamespace(choices=[SimpleNamespace(message=message, finish_reason="stop")])


class ChunkIntegrityTests(unittest.TestCase):
    def setUp(self):
        # Real strict decoding, with a deterministic local vocabulary of single
        # bytes. Every non-ASCII character spans multiple tokens. No downloads.
        encoding = tiktoken.Encoding(
            name="local_bytes", pat_str=r"(?s).+",
            mergeable_ranks={bytes([i]): i for i in range(256)},
            special_tokens={"<|reserved|>": 256},
        )
        self.enterContext(patch.object(tiktoken, "get_encoding", return_value=encoding))
        self.client = Mock()
        self.create = self.client.chat.completions.create
        stubs = {
            "openai": SimpleNamespace(OpenAI=Mock(return_value=self.client)),
            "dotenv": SimpleNamespace(load_dotenv=lambda: None),
        }
        with patch.dict(sys.modules, stubs), redirect_stdout(io.StringIO()):
            self.config = sys.modules["config"] = load_script("config.py")
            sys.modules["utils"] = load_script("utils.py")
            self.summary = load_script(SUMMARY)
            self.translation = load_script(TRANSLATE)

    def test_only_a_normal_stop_without_a_refusal_is_accepted(self):
        validate = self.config.require_response_text
        message = SimpleNamespace(content=" text ")
        choice = SimpleNamespace(message=message)
        with self.assertRaisesRegex(ValueError, "normal stop"):
            validate(choice)
        for reason in (None, "tool_calls", "function_call", "unknown"):
            with self.subTest(reason=reason), self.assertRaisesRegex(ValueError, "normal stop"):
                choice.finish_reason = reason
                validate(choice)
        choice.finish_reason = "stop"
        self.assertEqual(validate(choice), " text ")
        message.refusal = ""
        with self.assertRaisesRegex(ValueError, "refused"):
            validate(choice)

    def test_summary_reports_model_mapping_but_counts_only_local_text(self):
        model = self.config.USER_CONFIG["llm_params"]["model"]
        self.assertEqual(tiktoken.encoding_name_for_model(model), "o200k_base")
        self.assertEqual(self.summary.ENCODING_NAME, "cl100k_base")
        self.assertEqual(self.summary.MAX_INPUT_TOKENS, 7000)
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "in"
            source.mkdir()
            (source / SOURCE).write_text("input", encoding="utf-8")
            self.summary.get_api_key = lambda: "synthetic"
            self.create.return_value = reply("ok")
            with self.assertLogs(self.summary.logger, level="INFO") as logs:
                self.assertTrue(self.summary.process_summaries(str(source), str(Path(tmp) / "out"), {}))
            self.assertIn("7000 tokens under cl100k_base. Model gpt-4o-mini maps to o200k_base.", "\n".join(logs.output))
            self.assertEqual(self.create.call_args.kwargs["model"], model)
            self.assertEqual(self.create.call_args.kwargs["max_tokens"], 1000)
            self.assertTrue(all(c.args == ("cl100k_base",) for c in tiktoken.get_encoding.call_args_list))
            self.assertTrue(tiktoken.get_encoding.called)

    def test_unusable_replies_create_neither_output_nor_temporary_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / SOURCE
            src.write_text("input", encoding="utf-8")
            out = Path(tmp) / "out"
            for value in ("", " \t\u2003\n", None, 42, ["not text"]):
                with self.subTest(value=value):
                    self.create.return_value = reply(value)
                    self.assertFalse(self.summary.process_file(str(src), self.client, str(out)))
                    self.assertFalse(self.translation.process_literature_summary(
                        str(src), str(out), self.client, "French",
                    ))
                    self.assertFalse(list(out.rglob("*.md*")))
            self.assertEqual(self.create.call_count, 10)

    def test_mixed_summary_failure_then_retry_preserves_nonblank_formatting(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "in"
            source.mkdir()
            (source / SOURCE).write_text("one two", encoding="utf-8")
            out = Path(tmp) / "out"
            self.summary.get_api_key = lambda: "synthetic"
            self.summary.build_summary_chunks = lambda *args: ["one", "two"]
            self.create.side_effect = [reply("valid"), reply(""), reply("  α\n"), reply("\tβ ")]
            self.assertFalse(self.summary.process_summaries(str(source), str(out), {}))
            self.assertFalse(list(out.iterdir()))
            self.assertTrue(self.summary.process_summaries(str(source), str(out), {}))
            self.assertEqual((out / SOURCE).read_bytes(), "  α\n\n\n\tβ ".encode())
            self.assertTrue(self.summary.process_summaries(str(source), str(out), {}))
            self.assertEqual(self.create.call_count, 4)

    def test_forced_refresh_only_replaces_after_all_valid_replies(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "in"
            source.mkdir()
            (source / SOURCE).write_text("a" * 3001, encoding="utf-8")
            out = Path(tmp) / "out"
            dest = out / "French" / f"translated_French_{SOURCE}"
            dest.parent.mkdir(parents=True)
            dest.write_bytes(b"old\r\n")
            self.translation.get_api_key = lambda: "synthetic"
            self.translation.TARGET_LANGUAGES = ["French"]
            batch = self.translation.process_literature_summaries
            self.create.side_effect = [reply("ok"), reply(None), reply("  oui"), reply("déjà\n ")]
            self.assertFalse(batch(str(source), str(out), {}, force=True))
            self.assertEqual(dest.read_bytes(), b"old\r\n")
            self.assertFalse(dest.with_suffix(".md.tmp").exists())
            self.assertTrue(batch(str(source), str(out), {}))
            self.assertEqual(self.create.call_count, 2)
            self.assertTrue(batch(str(source), str(out), {}, force=True))
            self.assertEqual(dest.read_bytes(), "  oui\ndéjà\n ".encode())
            self.assertEqual(self.create.call_count, 4)

    def test_unicode_cuts_preserve_source_and_skip_partial_overlap(self):
        split = self.config.chunk_text
        text = "aé漢🐜\ufffdZ" * 3
        for size in (4, 5, 8):
            with self.subTest(size=size):
                parts = split(text, size, 0, "local_bytes")
                self.assertEqual("".join(parts), text)
                self.assertTrue(all(0 < len(s.encode()) <= size for s in parts))
        self.assertEqual(split("a🐜b🐜c", 5, 3, "local_bytes"), ["a🐜", "b🐜", "c"])
        self.assertEqual(split("abc🐜d", 4, 3, "local_bytes"), ["abc", "🐜", "d"])
        self.assertEqual(split("a🐜bc", 5, 4, "local_bytes"), ["a🐜", "🐜b", "bc"])

    def test_impossible_unicode_budget_fails_before_any_request(self):
        with self.assertRaisesRegex(ValueError, "Unicode character"):
            self.config.chunk_text("🐜", 1, 0, "local_bytes")
        self.config.USER_CONFIG["overlap"] = 0
        self.summary.MAX_INPUT_TOKENS = len(self.summary.SUMMARY_PROMPT_TEMPLATE.format(chunk="").encode()) + 1
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / SOURCE
            src.write_text("a🐜", encoding="utf-8")
            out = Path(tmp) / "out"
            self.assertFalse(self.summary.process_file(str(src), self.client, str(out)))
            self.create.assert_not_called()
            self.assertFalse(out.exists())

    def test_prompt_is_recounted_after_joining_instructions_and_text(self):
        self.config.USER_CONFIG["overlap"] = 0
        prefix = self.summary.SUMMARY_PROMPT_TEMPLATE.format(chunk="")
        budget = len(prefix.encode()) + 5

        def count(prompt, encoding_name):
            # Simulate one extra token created by the join with the instructions.
            return len(prompt.encode()) + int(prompt.startswith(prefix + "a"))

        self.summary.num_tokens_from_string = count
        parts = self.summary.build_summary_chunks("a🐜z", budget, "local_bytes")
        self.assertEqual(parts, ["a", "🐜z"])
        self.assertTrue(all(count(prefix + s, "local_bytes") <= budget for s in parts))
