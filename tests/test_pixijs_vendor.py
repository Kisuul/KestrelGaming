"""Pinned official PixiJS Agent Skills integrity and discovery tests (offline)."""
from pathlib import Path
import hashlib
import json
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "third_party/pixijs-skills/manifest.json"
sys.path.insert(0, str(ROOT / "tools"))
from validate_seed import targets


class PixiVendorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))

    def test_upstream_pin_and_import_counts(self):
        self.assertEqual(self.manifest["upstream_commit"], "93784384269b1d8677fb2ae166c81d750cba4281")
        self.assertEqual(len(self.manifest["files"]), 83)
        skills = {r["path"] for r in self.manifest["files"] if r["path"].endswith("/SKILL.md")}
        self.assertEqual(skills, {"skills/pixijs/SKILL.md", "skills/pixijs-3d/SKILL.md"})

    def test_imported_file_set_is_exact(self):
        expected = {r["path"] for r in self.manifest["files"]}
        actual = {
            file.relative_to(ROOT).as_posix()
            for directory in (ROOT / "skills").iterdir()
            if directory.is_dir() and (directory.name == "pixijs" or directory.name.startswith("pixijs-"))
            for file in directory.rglob("*")
            if file.is_file()
        }
        self.assertEqual(actual, expected)

    def test_all_imported_blobs_match_pinned_sha(self):
        for entry in self.manifest["files"]:
            with self.subTest(path=entry["path"]):
                data = (ROOT / entry["path"]).read_bytes()
                self.assertEqual(len(data), entry["size"])
                object_bytes = f"blob {len(data)}\0".encode("ascii") + data
                self.assertEqual(hashlib.sha1(object_bytes).hexdigest(), entry["sha"])

    def test_catalog_routes_to_all_imported_skills(self):
        files = {ROOT / entry["path"] for entry in self.manifest["files"]}
        entrypoints = {path for path in files if path.name == "SKILL.md"}
        index = ROOT / "skills/INDEX.md"
        errors = []
        indexed = targets(index, index.read_text(encoding="utf-8"), ROOT, errors)
        self.assertTrue(entrypoints.issubset(indexed))

        pending = list(entrypoints)
        visited = set()
        while pending:
            path = pending.pop()
            if path in visited:
                continue
            visited.add(path)
            linked = targets(path, path.read_text(encoding="utf-8"), ROOT, errors)
            pending.extend((linked & files) - visited)
        self.assertEqual(errors, [])
        self.assertEqual(visited, files)

    def test_mit_notice_retained(self):
        license_text = (ROOT / "third_party/pixijs-skills/LICENSE").read_text(encoding="utf-8")
        self.assertIn("MIT License", license_text)
        self.assertIn("Copyright (c) 2026 PixiJS", license_text)
        self.assertIn("Permission is hereby granted", license_text)


if __name__ == "__main__":
    unittest.main()
