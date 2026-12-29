from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))

from generate_catalog import render_catalog
from skilllib import parse_frontmatter


class FinalReviewFixTests(unittest.TestCase):
    def test_explicit_string_tags_override_portability_ambiguity(self):
        for scalar in ("1e3", "08"):
            with self.subTest(scalar=scalar):
                metadata, _body = parse_frontmatter(
                    "---\n"
                    "name: sample-skill\n"
                    f"description: !!str {scalar}\n"
                    'version: "1.0.0"\n'
                    "---\n# Body\n"
                )
                self.assertEqual(metadata["description"], scalar)
                self.assertIsInstance(metadata["description"], str)

    def test_signed_nan_like_plain_scalars_remain_strings(self):
        for scalar in ("+.nan", "-.NaN"):
            with self.subTest(scalar=scalar):
                metadata, _body = parse_frontmatter(
                    "---\n"
                    "name: sample-skill\n"
                    f"description: {scalar}\n"
                    'version: "1.0.0"\n'
                    "---\n# Body\n"
                )
                self.assertEqual(metadata["description"], scalar)
                self.assertIsInstance(metadata["description"], str)

    def test_catalog_sanitizes_decoded_category_newlines_and_pipes(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            root = repo / "skills" / "sample-skill"
            root.mkdir(parents=True)
            (root / "SKILL.md").write_text(
                "---\n"
                "name: sample-skill\n"
                'description: "Sample."\n'
                'version: "1.0.0"\n'
                'category: "safe\\n| injected | row |"\n'
                "---\n# Sample\n",
                encoding="utf-8",
            )

            catalog = render_catalog(repo)
            rows = [line for line in catalog.splitlines() if line.startswith("| [`")]
            self.assertEqual(len(rows), 1)
            self.assertIn(r"safe \| injected \| row \|", rows[0])


if __name__ == "__main__":
    unittest.main()
