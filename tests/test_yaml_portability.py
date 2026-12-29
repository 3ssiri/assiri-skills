from __future__ import annotations

import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))

from skilllib import parse_frontmatter


class YamlPortabilityTests(unittest.TestCase):
    def test_rejects_plain_scalars_retyped_by_yaml_12(self):
        for scalar in ("1e3", "+1e3", "-2E4", "0o7", "+0o10"):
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

    def test_quoted_yaml_12_ambiguous_scalars_remain_strings(self):
        for scalar in ("1e3", "0o7"):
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

    def test_rejects_excessive_collection_nesting_before_load(self):
        nested = "[" * 80 + "x" + "]" * 80
        with self.assertRaisesRegex(ValueError, "nesting exceeds 64 collections"):
            parse_frontmatter(
                "---\n"
                "name: sample-skill\n"
                f"description: {nested}\n"
                'version: "1.0.0"\n'
                "---\n# Body\n"
            )


if __name__ == "__main__":
    unittest.main()
