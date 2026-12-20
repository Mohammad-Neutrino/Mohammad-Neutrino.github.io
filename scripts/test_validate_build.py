"""Regression tests for the pre-deployment site validator."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from generate_site import PAGES, ROOT
from validate_build import validate


class BuildValidationTests(unittest.TestCase):
    def setUp(self):
        self.directory = TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.site = Path(self.directory.name)
        self.notes = ["posts/example/index.html"]
        names = [*PAGES, "notes.html", *self.notes]
        for name in names:
            path = self.site / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text('<html><body id="content"></body></html>')
        base = "https://mohammad-neutrino.github.io/"
        urls = [base + ("" if name == "index.html" else name.removesuffix("index.html") if name.endswith("/index.html") else name) for name in names if name != "404.html"]
        (self.site / "sitemap.xml").write_text('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + ''.join(f'<url><loc>{url}</loc></url>' for url in urls) + '</urlset>')
        (self.site / "assets").mkdir()
        (self.site / "assets/image.webp").touch()
        (self.site / "index.html").write_text('<html><body><a href="/posts/example/#content">Note</a><img src="assets/image.webp" srcset="assets/image.webp 480w"><a href="https://example.org">External</a></body></html>')

    def errors(self):
        return validate(self.site, self.notes)[0]

    def test_valid_site(self):
        self.assertEqual(self.errors(), [])

    def test_quarto_header_without_quarto_content_id(self):
        header = (ROOT / "includes/quarto-header.html").read_text()
        # Quarto layouts may omit the quarto-content ID. The shared header
        # must provide a real skip-link target even before JavaScript runs.
        for name in ("notes.html", *self.notes):
            (self.site / name).write_text('<html><body>' + header + '<main><h1 id="content">Notes</h1></main></body></html>')
        self.assertEqual(self.errors(), [])

    def test_missing_image_and_fragment(self):
        (self.site / "assets/image.webp").unlink()
        (self.site / self.notes[0]).write_text('<html><body></body></html>')
        errors = self.errors()
        self.assertTrue(any('Missing or out-of-root resource' in error for error in errors))
        self.assertTrue(any('Missing fragment' in error for error in errors))

    def test_missing_page_and_sitemap(self):
        (self.site / "notes.html").unlink()
        (self.site / "sitemap.xml").write_text('<urlset/>')
        errors = self.errors()
        self.assertIn('Missing page: notes.html', errors)
        self.assertIn('Missing sitemap entry: notes.html', errors)


if __name__ == "__main__":
    unittest.main()
