from __future__ import annotations

import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))

from skilllib import parse_frontmatter


class YamlLeadingZeroPortabilityTests(unittest.TestCase):
    def test_rejects_plain_leading_zero_yaml_12_integers(self):
        for scalar in ("08", "019", "+08", "-019"):
            with self.subTest(scalar=scalar):
                with self.assertRaisesRegex(
                    ValueError,
                    "ambiguous between YAML 1.1 and YAML 1.2",
                ):
                    parse_frontmatter(
                        "---\n"
                        "name: sample-skill\n"
                        f"description: {scalar}\n"
                        'version: "1.0.0"\n'
                        "---\n# Body\n"
                    )

    def test_quoted_leading_zero_values_remain_strings(self):
        for scalar in ("08", "019", "+08", "-019"):
            with self.subTest(scalar=scalar):
                metadata, _body = parse_frontmatter(
                    "---\n"
                    "name: sample-skill\n"
                    f'description: "{scalar}"\n'
                    'version: "1.0.0"\n'
                    "---\n# Body\n"
                )
                self.assertEqual(metadata["description"], scalar)
                self.assertIsInstance(metadata["description"], str)


if __name__ == "__main__":
    unittest.main()
