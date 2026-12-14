import io
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from pinfetch import cli


class DoctorTests(unittest.TestCase):
    def run_doctor(self, value, kitten=None, terminal="ghostty", tmux=True):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            launcher = root / "pinfetch"
            launcher.touch()
            picture = root / "panel.png"
            picture.touch()
            if value == "existing-image":
                value = str(picture)
            if value == "missing-image":
                value = str(root / "missing.png")
            cfg = {"content": "preset:compact"}
            if value is not None:
                cfg["image"] = value
            output = io.StringIO()
            with patch.object(cli, "_install_terminal", return_value=terminal), \
                    patch.object(cli.config, "load", return_value=cfg), \
                    patch.object(cli.image, "kitten_cmd", return_value=kitten) as probe, \
                    patch.object(cli.shutil, "which", side_effect=lambda name: None if name == "tmux" and not tmux else name), \
                    patch.object(cli.sysinfo, "fastfetch_path", return_value="fastfetch"), \
                    patch.multiple(cli.paths, LAUNCHER=launcher, BIN_DIR=root,
                                   KITTY_CONF=root / "kitty.conf", RC_FILES={"bash": root / ".bashrc"}), \
                    patch.object(cli.setup_files, "has_block", return_value=True), \
                    patch.object(cli.setup_files, "remote_is_on", return_value=False), \
                    patch.object(cli.setup_files, "conflicts_in_kitty_conf", return_value=[]), \
                    patch.dict(os.environ, {"PATH": str(root)}), redirect_stdout(output):
                status = cli.cmd_doctor(None)
                return status, output.getvalue(), probe.call_count

    def test_empty_image(self):
        self.assertEqual(self.run_doctor("")[::2], (0, 0))

    def test_missing_image_key(self):
        self.assertEqual(self.run_doctor(None)[::2], (0, 0))

    def test_explicit_none(self):
        self.assertEqual(self.run_doctor("none")[::2], (0, 0))

    def test_case_insensitive_none(self):
        self.assertEqual(self.run_doctor("NONE")[::2], (0, 0))

    def test_configured_image_requires_kitten(self):
        status, output, calls = self.run_doctor("existing-image")
        self.assertEqual((status, calls), (1, 1))
        self.assertIn("kitten icat is needed", output)

    def test_configured_image_with_kitten(self):
        self.assertEqual(self.run_doctor("existing-image", kitten=["kitten"])[::2], (0, 1))

    def test_missing_file_still_fails(self):
        status, output, calls = self.run_doctor("missing-image", kitten=["kitten"])
        self.assertEqual((status, calls), (1, 1))
        self.assertIn("image file not found", output)

    def test_tmux_still_required(self):
        status, output, calls = self.run_doctor("none", tmux=False)
        self.assertEqual((status, calls), (1, 0))
        self.assertIn("tmux is needed", output)

    def test_kitty_check_unchanged(self):
        status, output, calls = self.run_doctor("", terminal="kitty")
        self.assertEqual((status, calls), (1, 1))
        self.assertIn("kitten not found", output)


if __name__ == "__main__":
    unittest.main()
