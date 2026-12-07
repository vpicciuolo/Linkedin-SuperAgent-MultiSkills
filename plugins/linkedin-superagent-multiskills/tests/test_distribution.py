"""Tests for portable OYYO LinkedIn distributions.

VINCENZO PICCIUOLO (C) 2026 HRN INNOVATION TECHNOLOGIES LTD
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

import importlib.util
import sys
import subprocess
import tempfile
import unittest
import zipfile
from pathlib import Path

TEST_TEMP_ROOT = Path(__file__).resolve().parent / ".tmp"
TEST_TEMP_ROOT.mkdir(exist_ok=True)


def load_script(name: str):
    path = Path(__file__).resolve().parents[1] / "scripts" / name
    spec = importlib.util.spec_from_file_location(path.stem, path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


distribution = load_script("build_distribution.py")
installer = load_script("install_skills.py")
doctor = load_script("linkedin_skill_doctor.py")


class DistributionTests(unittest.TestCase):
    def test_portable_bundle_contains_every_skill_and_credit(self) -> None:
        bundle = distribution.portable_bundle()
        skills = sorted((distribution.PLUGIN_ROOT / "skills").glob("*/SKILL.md"))
        for skill in skills:
            self.assertIn(f"Skill file: {skill.parent.name}/SKILL.md", bundle)
        self.assertIn("VINCENZO PICCIUOLO (C) 2026 HRN INNOVATION TECHNOLOGIES LTD", bundle)
        self.assertIn("LinkedIn automation warning", bundle)

    def test_embedded_references_and_licenses(self):
        bundle = distribution.portable_bundle()
        for name in distribution.SKILL_RESOURCES:
            self.assertIn(f"## Reference: {name}", bundle)
        self.assertIn("Copyright (c) 2026 Cipher (iamcipherdev)", bundle)
        self.assertIn("Copyright (c) 2025 Siqi Chen", bundle)
        self.assertIn("](#feed-distribution)", bundle)
        self.assertNotIn("](../oyyo-linkedin/", bundle)

    def test_release_zip_installs_offline(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            result = distribution.build(root)
            with zipfile.ZipFile(result["plugin_zip"]) as archive:
                self.assertIsNone(archive.testzip())
                self.assertFalse(any(".bak" in name or "__pycache__" in name for name in archive.namelist()))
                archive.extractall(root)
            plugin = root / distribution.PLUGIN_ROOT.name
            target = root / "offline" / "skills"
            subprocess.run([sys.executable, str(plugin / "scripts" / "install_skills.py"),
                            "--target", str(target)], check=True, capture_output=True)
            report = doctor.audit(target.parent)
            self.assertEqual(report["missing"], [])
            self.assertEqual(report["skill_files"], 26)
            self.assertTrue((plugin / "LICENSE").is_file())

    def test_zip_has_one_plugin_root_and_manifest(self) -> None:
        with tempfile.TemporaryDirectory(dir=TEST_TEMP_ROOT) as directory:
            result = distribution.build(Path(directory))
            with zipfile.ZipFile(result["plugin_zip"]) as archive:
                names = archive.namelist()
        self.assertIn(
            "linkedin-superagent-multiskills/.codex-plugin/plugin.json",
            names,
        )
        self.assertTrue(all(name.startswith("linkedin-superagent-multiskills/") for name in names))


class InstallerTests(unittest.TestCase):
    def test_preserves_custom_support_files_and_reports_missing_resources(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            target = base / "skills"
            installer.install(target)
            voice = base / "templates" / "voice.md"
            voice.write_text("local voice", encoding="utf-8")
            result = installer.install(target)
            self.assertEqual(voice.read_text(encoding="utf-8"), "local voice")
            self.assertIn(str(Path("templates/voice.md")), result["conflicts"])
            (target / "linkedin-analytics" / "scripts" / "reach.py").unlink()
            self.assertTrue(doctor.audit(base)["missing"])

    def test_installs_and_preserves_existing_skills(self) -> None:
        with tempfile.TemporaryDirectory(dir=TEST_TEMP_ROOT) as directory:
            target = Path(directory) / "skills"
            first = installer.install(target)
            second = installer.install(target)
        self.assertEqual(len(first["installed"]), 26)
        self.assertEqual(len(second["skipped"]), 26)


if __name__ == "__main__":
    unittest.main()
