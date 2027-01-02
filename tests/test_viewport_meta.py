"""Regression tests for viewport metadata on full HTML pages."""
from __future__ import annotations

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PKG = ROOT / "samverk"
VIEWPORT = ('<meta name="viewport" '
            'content="width=device-width, initial-scale=1">')
HEAD_OK = re.compile(
    r"<head>(?:<meta charset=\"utf-8\">)?"
    + re.escape(VIEWPORT))


def rendered(text):
    # Source in double-quoted literals escapes the tag's
    # quotes; the rendered page carries real quotes.
    return text.replace('\\"', '"')


def page_modules():
    return sorted(p for p in PKG.glob("*.py")
                  if "<!DOCTYPE html" in (source := p.read_text()) and "<head>" in source)


class ViewportMetaTests(unittest.TestCase):
    def test_census_finds_all_page_modules(self):
        self.assertTrue(page_modules())

    def test_every_page_module_carries_viewport(self):
        for path in page_modules():
            self.assertIn(VIEWPORT, rendered(path.read_text()), path.name)

    def test_every_head_site_carries_viewport(self):
        sites = 0
        for path in page_modules():
            text = rendered(path.read_text())
            heads = [m.start() for m in re.finditer(r"<head>", text)]
            self.assertTrue(heads, path.name)
            for start in heads:
                sites += 1
                self.assertIsNotNone(
                    HEAD_OK.match(text, start),
                    f"{path.name}: head at {start} lacks viewport")
        self.assertGreater(sites, 0)

    def test_no_duplicate_viewport_per_head(self):
        for path in page_modules():
            text = rendered(path.read_text())
            self.assertEqual(text.count(VIEWPORT),
                             text.count("<head>"), path.name)


if __name__ == "__main__":
    unittest.main()
