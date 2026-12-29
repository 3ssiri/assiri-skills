from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))

from generate_catalog import render_catalog
from install_skill import ensure_non_overlapping_paths
from new_skill import render_skill_template
from skilllib import SEMVER_RE, Skill, dump_frontmatter, parse_frontmatter, validate_skill


class ToolingTests(unittest.TestCase):
    def test_parse_frontmatter(self):
        md, body = parse_frontmatter(
            "---\nname: sample-skill\ndescription: \"Sample.\"\ntags: [one, two]\n---\n# Body\n"
        )
        self.assertEqual(md["name"], "sample-skill")
        self.assertEqual(md["tags"], ["one", "two"])
        self.assertIn("# Body", body)

    def test_frontmatter_requires_exact_closing_delimiter(self):
        with self.assertRaises(ValueError):
            parse_frontmatter("---\nname: sample-skill\ndescription: \"Sample.\"\n----\n# Body\n")

    def test_frontmatter_requires_mapping(self):
        with self.assertRaises(ValueError):
            parse_frontmatter("---\n- one\n- two\n---\n# Body\n")

    def test_frontmatter_rejects_aliases_before_construction(self):
        with self.assertRaisesRegex(ValueError, "YAML aliases are not allowed"):
            parse_frontmatter(
                "---\n"
                "name: sample-skill\n"
                "description: Sample\n"
                "category: &shared [one, two]\n"
                "extra: *shared\n"
                "---\n# Body\n"
            )

    def test_standard_yaml_double_quoted_escapes(self):
        md, _body = parse_frontmatter(
            '---\nname: sample-skill\ndescription: "Use\\x20this\\U00000021"\n---\n# Body\n'
        )
        self.assertEqual(md["description"], "Use this!")

    def test_malformed_base_prefixes_remain_plain_strings(self):
        for scalar in ("0b_", "0x_", "0o_"):
            with self.subTest(scalar=scalar):
                md, _body = parse_frontmatter(
                    f"---\nname: sample-skill\ndescription: {scalar}\n---\n# Body\n"
                )
                self.assertEqual(md["description"], scalar)

    def test_safe_loader_integer_underscore_semantics_are_preserved(self):
        cases = {
            "1__0": 10,
            "1_": 1,
            "0x_A": 10,
            "0b_1": 1,
            "0_": 0,
        }
        for scalar, expected in cases.items():
            with self.subTest(scalar=scalar):
                md, _body = parse_frontmatter(
                    f"---\nname: sample-skill\ndescription: {scalar}\n---\n# Body\n"
                )
                self.assertEqual(md["description"], expected)
                self.assertIsInstance(md["description"], int)

    def test_invalid_timestamps_are_normalized_as_frontmatter_errors(self):
        for scalar in ("2026-02-30", "2026-01-01T25:00:00"):
            with self.subTest(scalar=scalar):
                with self.assertRaisesRegex(ValueError, "Invalid YAML frontmatter"):
                    parse_frontmatter(
                        f"---\nname: sample-skill\ndescription: {scalar}\n---\n# Body\n"
                    )

    def test_explicit_tag_constructor_failures_are_normalized(self):
        for scalar in ("!!bool maybe", "!!int ''", "!!float ''", "!!timestamp nope"):
            with self.subTest(scalar=scalar):
                with self.assertRaisesRegex(ValueError, "Invalid YAML frontmatter"):
                    parse_frontmatter(
                        f"---\nname: sample-skill\ndescription: {scalar}\n---\n# Body\n"
                    )

    def test_yaml_11_boolean_spellings_are_not_descriptions(self):
        for scalar in ("yes", "no", "on", "off"):
            with self.subTest(scalar=scalar), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp) / "sample-skill"
                root.mkdir()
                file = root / "SKILL.md"
                file.write_text(
                    "---\n"
                    "name: sample-skill\n"
                    f"description: {scalar}\n"
                    'version: "1.0.0"\n'
                    "author: test\n"
                    "---\n# Sample\n",
                    encoding="utf-8",
                )
                metadata, body = parse_frontmatter(file.read_text(encoding="utf-8"))
                errors, _warnings = validate_skill(Skill(root, file, metadata, body))
                self.assertIn("description must be a string", errors)

    def test_dump_frontmatter_escapes_yaml_forbidden_control_characters(self):
        description = "before\u0080after"
        rendered = dump_frontmatter(
            {
                "name": "sample-skill",
                "description": description,
                "version": "1.0.0",
                "author": "3ssiri",
            }
        )
        self.assertNotIn("\u0080", rendered)
        self.assertIn("\\x80", rendered)
        md, _body = parse_frontmatter(rendered + "\n# Body\n")
        self.assertEqual(md["description"], description)

    def test_dump_frontmatter_quotes_yaml_12_ambiguous_strings(self):
        for description in ("1e3", "0o7", "true", "null", "2026-01-01"):
            with self.subTest(description=description):
                rendered = dump_frontmatter(
                    {
                        "name": "sample-skill",
                        "description": description,
                        "version": "1.0.0",
                        "author": "3ssiri",
                    }
                )
                self.assertIn(f'"description": "{description}"', rendered)
                md, _body = parse_frontmatter(rendered + "\n# Body\n")
                self.assertEqual(md["description"], description)
                self.assertIsInstance(md["description"], str)

    def test_skill_template_does_not_reprocess_tokens_inside_metadata(self):
        template = (REPO / "templates" / "skill" / "SKILL.md").read_text(encoding="utf-8")
        description = "Use {{version_yaml}} and {{author_yaml}} literally in docs"
        rendered = render_skill_template(
            template,
            name="sample-skill",
            description=description,
            version="0.1.0",
            author="3ssiri",
        )
        md, body = parse_frontmatter(rendered)
        self.assertEqual(md["description"], description)
        self.assertEqual(md["metadata"]["version"], "0.1.0")
        self.assertEqual(md["metadata"]["author"], "3ssiri")
        self.assertIn("# sample-skill", body)

    def test_skill_template_round_trips_control_characters(self):
        template = (REPO / "templates" / "skill" / "SKILL.md").read_text(encoding="utf-8")
        description = "control\u0080character"
        rendered = render_skill_template(
            template,
            name="sample-skill",
            description=description,
            version="0.1.0",
            author="3ssiri",
        )
        self.assertNotIn("\u0080", rendered)
        md, _body = parse_frontmatter(rendered)
        self.assertEqual(md["description"], description)

    def test_validation_accepts_valid_skill(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "sample-skill"
            root.mkdir()
            file = root / "SKILL.md"
            file.write_text(
                "---\nname: sample-skill\ndescription: \"Sample.\"\nmetadata:\n  version: \"1.0.0\"\n  author: test\n---\n# Sample\n",
                encoding="utf-8",
            )
            metadata, body = parse_frontmatter(file.read_text(encoding="utf-8"))
            errors, _warnings = validate_skill(Skill(root, file, metadata, body))
            self.assertEqual(errors, [])

    def test_validation_rejects_directory_mismatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "actual"
            root.mkdir()
            file = root / "SKILL.md"
            file.write_text(
                "---\nname: different\ndescription: \"Sample.\"\n---\n# Sample\n",
                encoding="utf-8",
            )
            metadata, body = parse_frontmatter(file.read_text(encoding="utf-8"))
            errors, _warnings = validate_skill(Skill(root, file, metadata, body))
            self.assertTrue(any("must match directory" in e for e in errors))

    def test_validation_rejects_non_string_descriptions(self):
        for scalar in ("true", "123", "1.25", "null", "~"):
            with self.subTest(scalar=scalar), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp) / "sample-skill"
                root.mkdir()
                file = root / "SKILL.md"
                file.write_text(
                    "---\n"
                    "name: sample-skill\n"
                    f"description: {scalar}\n"
                    'version: "1.0.0"\n'
                    "author: test\n"
                    "---\n# Sample\n",
                    encoding="utf-8",
                )
                metadata, body = parse_frontmatter(file.read_text(encoding="utf-8"))
                errors, _warnings = validate_skill(Skill(root, file, metadata, body))
                self.assertIn("description must be a string", errors)

    def test_validation_rejects_non_string_tags(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "sample-skill"
            root.mkdir()
            file = root / "SKILL.md"
            file.write_text(
                "---\nname: sample-skill\ndescription: \"Sample.\"\ntags: [one, 2]\n---\n# Sample\n",
                encoding="utf-8",
            )
            metadata, body = parse_frontmatter(file.read_text(encoding="utf-8"))
            errors, _warnings = validate_skill(Skill(root, file, metadata, body))
            self.assertIn("tags must be a list of strings", errors)

    def test_validation_rejects_non_string_category(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "sample-skill"
            root.mkdir()
            file = root / "SKILL.md"
            file.write_text(
                "---\nname: sample-skill\ndescription: \"Sample.\"\ncategory: [one, two]\n---\n# Sample\n",
                encoding="utf-8",
            )
            metadata, body = parse_frontmatter(file.read_text(encoding="utf-8"))
            errors, _warnings = validate_skill(Skill(root, file, metadata, body))
            self.assertIn("category must be a string", errors)

    def test_catalog_rejects_non_string_fields(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            root = repo / "skills" / "sample-skill"
            root.mkdir(parents=True)
            (root / "SKILL.md").write_text(
                "---\n"
                "name: sample-skill\n"
                'description: "Sample."\n'
                'version: "1.0.0"\n'
                "category: [one, two]\n"
                "---\n# Sample\n",
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "catalog field 'category' must be a string"):
                render_catalog(repo)

    def test_semver_20_rules(self):
        valid = ["0.0.0", "1.0.0", "1.0.0-alpha", "1.0.0-alpha.1+build.5"]
        invalid = [
            "01.0.0",
            "1.01.0",
            "1.0.00",
            "1.0",
            "1.0.0-01",
            "1١.0.0",
            "1.0.0-١a",
            "1.0.0-1١",
        ]
        for version in valid:
            self.assertIsNotNone(SEMVER_RE.fullmatch(version), version)
        for version in invalid:
            self.assertIsNone(SEMVER_RE.fullmatch(version), version)

    def test_validation_rejects_sensitive_filename_variants(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "sample-skill"
            root.mkdir()
            file = root / "SKILL.md"
            file.write_text(
                "---\nname: sample-skill\ndescription: \"Sample.\"\nmetadata:\n  version: \"1.0.0\"\n  author: test\n---\n# Sample\n",
                encoding="utf-8",
            )
            (root / ".env.production").write_text("SECRET=x", encoding="utf-8")
            (root / "service-account.json").write_text("{}", encoding="utf-8")
            metadata, body = parse_frontmatter(file.read_text(encoding="utf-8"))
            errors, _warnings = validate_skill(Skill(root, file, metadata, body))
            self.assertTrue(any(".env.production" in e for e in errors))
            self.assertTrue(any("service-account.json" in e for e in errors))

    def test_env_example_is_allowed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "sample-skill"
            root.mkdir()
            file = root / "SKILL.md"
            file.write_text(
                "---\nname: sample-skill\ndescription: \"Sample.\"\nmetadata:\n  version: \"1.0.0\"\n  author: test\n---\n# Sample\n",
                encoding="utf-8",
            )
            (root / ".env.example").write_text("TOKEN=", encoding="utf-8")
            metadata, body = parse_frontmatter(file.read_text(encoding="utf-8"))
            errors, _warnings = validate_skill(Skill(root, file, metadata, body))
            self.assertFalse(any(".env.example" in e for e in errors))

    def test_installer_rejects_source_overlap(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "skills" / "sample-skill"
            source.mkdir(parents=True)
            with self.assertRaises(ValueError):
                ensure_non_overlapping_paths(source, source)
            with self.assertRaises(ValueError):
                ensure_non_overlapping_paths(source, source / "nested")
            with self.assertRaises(ValueError):
                ensure_non_overlapping_paths(source, source.parent)
            ensure_non_overlapping_paths(source, Path(tmp) / "installed" / "sample-skill")

    def test_installer_allows_refresh_of_existing_external_symlink(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "repo" / "skills" / "sample-skill"
            source.mkdir(parents=True)
            destination = Path(tmp) / "installed" / "sample-skill"
            destination.parent.mkdir(parents=True)
            destination.symlink_to(source, target_is_directory=True)
            ensure_non_overlapping_paths(source, destination)

    def test_installer_rejects_symlink_path_lexically_inside_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "repo" / "skills" / "sample-skill"
            source.mkdir(parents=True)
            outside = Path(tmp) / "outside"
            outside.mkdir()
            destination = source / "nested"
            destination.symlink_to(outside, target_is_directory=True)
            with self.assertRaises(ValueError):
                ensure_non_overlapping_paths(source, destination)

    def test_catalog_contains_visual_director(self):
        catalog = render_catalog(REPO)
        self.assertIn("visual-director", catalog)
        self.assertIn("1.0.0", catalog)


if __name__ == "__main__":
    unittest.main()
