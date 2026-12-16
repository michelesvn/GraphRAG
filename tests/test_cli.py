"""Check common command-line and configuration behavior without services."""

import argparse
import contextlib
import io
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import evaluate
import main
from graphrag.cli import fallback_notice, startup_error
from graphrag.config import ConfigurationError, Settings


class ConfigurationTests(unittest.TestCase):
    def test_placeholder_is_rejected(self):
        with patch.dict(os.environ, {"NEO4J_PASSWORD": "replace_with_local_password"}, clear=True):
            with patch("dotenv.load_dotenv"):
                with self.assertRaises(ConfigurationError) as ctx:
                    Settings.from_env()
        self.assertIn("NEO4J_PASSWORD", startup_error(ctx.exception))

    def test_ollama_timeout_is_configurable(self):
        with patch.dict(os.environ, {"NEO4J_PASSWORD": "demo-only", "OLLAMA_TIMEOUT": "120"}, clear=True):
            with patch("dotenv.load_dotenv"):
                settings = Settings.from_env()
        self.assertEqual(settings.ollama_timeout, 120)
        self.assertNotIn("demo-only", repr(settings))

    def test_invalid_timeout_is_rejected(self):
        for timeout in ("0", "nan", "inf", "not-a-number"):
            with self.subTest(timeout=timeout):
                with patch.dict(os.environ, {"NEO4J_PASSWORD": "demo-only", "OLLAMA_TIMEOUT": timeout}, clear=True):
                    with patch("dotenv.load_dotenv"):
                        with self.assertRaises(ConfigurationError):
                            Settings.from_env()


class CLITests(unittest.IsolatedAsyncioTestCase):
    async def test_empty_question_does_not_initialize_pipeline(self):
        args = argparse.Namespace(question=" ", retrieval_profile="standard", verbose=False)
        with patch("main.open_pipeline") as pipeline, contextlib.redirect_stderr(io.StringIO()) as errors:
            self.assertEqual(await main.run(args), 2)
        pipeline.assert_not_called()
        self.assertIn("non-empty question", errors.getvalue())

    async def test_invalid_dataset_does_not_initialize_pipeline(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "missing.json"
            args = argparse.Namespace(dataset=path, retrieval_profile="standard", verbose=False, output=None)
            with patch("evaluate.open_pipeline") as pipeline:
                with self.assertRaises(evaluate.DatasetError):
                    await evaluate.run(args)
            pipeline.assert_not_called()

    def test_fallback_warning_is_visible_without_verbose(self):
        response = argparse.Namespace(fallback="match_return_only", error=None, answer="An answer.")
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()) as errors:
            main.display(response, verbose=False)
        self.assertIn("less precise", errors.getvalue())
        self.assertIsNone(fallback_notice("none"))

    def test_unknown_error_does_not_print_private_details(self):
        self.assertNotIn("private-connection-detail", startup_error(RuntimeError("private-connection-detail")))


if __name__ == "__main__":
    unittest.main()
