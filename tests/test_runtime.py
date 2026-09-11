from __future__ import annotations

import argparse
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "gpt-image" / "scripts"
sys.path.insert(0, str(SCRIPTS))

import _common  # noqa: E402


class RuntimeTests(unittest.TestCase):
    def test_validates_current_arbitrary_sizes(self) -> None:
        self.assertEqual(_common.validate_size("1024x1536"), "1024x1536")
        self.assertEqual(_common.validate_size("auto"), "auto")
        for value in ("0x1024", "1000x1000", "4096x1024", "1024x64", "tiny"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                _common.validate_size(value)

    def test_environment_key_wins_over_user_config(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "api-key"
            path.write_text("config-key", encoding="utf-8")
            with patch.dict(os.environ, {"OPENAI_API_KEY": "environment-key"}):
                self.assertEqual(_common.read_api_key(path), "environment-key")

    def test_reads_user_config_and_missing_key_fails(self) -> None:
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {}, clear=True):
            path = Path(directory) / "api-key"
            path.write_text("config-key\n", encoding="utf-8")
            self.assertEqual(_common.read_api_key(path), "config-key")
            path.unlink()
            with self.assertRaisesRegex(ValueError, "not configured"):
                _common.read_api_key(path)

    def test_output_paths_refuse_mismatch_and_overwrite(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "asset.png"
            args = argparse.Namespace(output=output, output_format="png", n=2, force=False)
            self.assertEqual(
                _common.output_paths(args),
                [Path(directory) / "asset_1.png", Path(directory) / "asset_2.png"],
            )
            args.output = Path(directory) / "asset.jpg"
            with self.assertRaisesRegex(ValueError, "does not match"):
                _common.output_paths(args)
            args.output = output
            args.n = 1
            output.write_bytes(b"existing")
            with self.assertRaisesRegex(ValueError, "Refusing to replace"):
                _common.output_paths(args)

    def test_prompt_file_and_compression_validation(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            prompt_file = Path(directory) / "prompt.txt"
            prompt_file.write_text("  a useful prompt  ", encoding="utf-8")
            args = argparse.Namespace(
                prompt=None,
                prompt_file=prompt_file,
                size="1024x1024",
                quality="medium",
                output_format="png",
                output_compression=80,
                n=1,
            )
            self.assertEqual(_common.prompt_text(args), "a useful prompt")
            with self.assertRaisesRegex(ValueError, "only valid"):
                _common.request_options(args)


if __name__ == "__main__":
    unittest.main()
