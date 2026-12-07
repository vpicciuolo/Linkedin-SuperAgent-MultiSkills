"""Regression tests for public organic member-post comparisons."""

from __future__ import annotations

import csv
import importlib.util
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / "skills" / "linkedin-analytics"
SPEC = importlib.util.spec_from_file_location("reach", SKILL / "scripts" / "reach.py")
assert SPEC and SPEC.loader
reach = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(reach)


class ReachTests(unittest.TestCase):
    def report(self, *rows, **options):
        header = (SKILL / "assets" / "reach-observations.csv").read_text(encoding="utf-8").strip()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "observations.csv"
            with path.open("w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=header.split(","))
                writer.writeheader()
                for row in rows:
                    writer.writerow({
                        "account": "demo", "scope": "public-member-organic", "post_id": "a",
                        "age_hours": 72, "impressions": "2,000", **row,
                    })
            return reach.analyze(path, "DEMO", **options)

    def test_pair_uses_impressions_and_preserves_unknowns(self):
        report = self.report(
            dict(pair="p", arm="control", out_of_network_pct="30%", members_reached=1000, profile_viewers=8),
            dict(post_id="b", pair="p", arm="trial", out_of_network_pct=40, qualified_participants=0),
        )
        self.assertEqual(report["posts"][0]["estimated_external_impressions"], 600)
        self.assertEqual(report["posts"][0]["profile_viewers_per_1000"], 4)
        self.assertEqual(report["medians"]["qualified_participants_per_1000"], {"n": 1, "median": 0})
        deltas = report["pairs"][0]["deltas"]
        self.assertEqual(deltas["estimated_external_impressions"], 200)
        self.assertEqual(deltas["out_of_network_pct"], 10)
        self.assertIsNone(deltas["profile_viewers_per_1000"])

    def test_tie_uses_earlier_observation(self):
        report = self.report(dict(age_hours=74), dict(age_hours=70), dict(age_hours=77))
        self.assertEqual(report["posts"][0]["age_hours"], 70)
        self.assertEqual(len(report["excluded"]), 2)

    def test_conflicts_and_invalid_observations_are_excluded(self):
        report = self.report({}, dict(impressions=2500), dict(account="other"), dict(scope="page"),
                             dict(age_hours=12), dict(out_of_network_pct="101%"), dict(post_id="b", impressions=0))
        self.assertEqual(report["posts"], [])
        self.assertEqual(len(report["excluded"]), 7)

    def test_snapshot_mode_has_no_comparisons(self):
        report = self.report(dict(age_hours="", pair="p", arm="control"), hours=None)
        self.assertEqual(len(report["posts"]), 1)
        self.assertEqual(report["medians"], {})
        self.assertEqual(report["pairs"], [])

    def test_invalid_window_and_incomplete_pair(self):
        with self.assertRaises(ValueError):
            self.report({}, tolerance=72)
        report = self.report(dict(pair="p", arm="control"))
        self.assertIn("status", report["pairs"][0])
