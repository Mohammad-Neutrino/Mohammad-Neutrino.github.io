#!/usr/bin/env python3
"""Check published pages, local resources, and internal links before deployment."""
import argparse
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit
import xml.etree.ElementTree as ET

from generate_site import ROOT, PAGES, read_notes


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__(convert_charrefs=True)
        self.ids = set()
        self.references = []
        self.feed(path.read_text(encoding="utf-8"))
        self.close()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if attrs.get("id"):
            self.ids.add(attrs["id"])
        if tag == "a" and attrs.get("name"):
            self.ids.add(attrs["name"])
        for key in ("href", "src", "poster"):
            if attrs.get(key):
                self.references.append((attrs[key], self.getpos()[0]))
        if attrs.get("srcset") and not attrs["srcset"].startswith("data:"):
            for item in attrs["srcset"].split(","):
                if item.strip():
                    self.references.append((item.strip().split()[0], self.getpos()[0]))


def validate(site, expected_notes):
    site = site.resolve()
    errors = []
    pages = {}
    expected = [*PAGES, "notes.html", *expected_notes]
    for name in expected:
        path = site / name
        if not path.is_file():
            errors.append(f"Missing page: {name}")
            continue
        pages[path] = Page(path)
    references = 0
    for path, page in list(pages.items()):
        for value, line in page.references:
            url = urlsplit(value)
            if url.scheme or url.netloc:
                continue
            references += 1
            target = (site / unquote(url.path.lstrip("/"))) if url.path.startswith("/") else (path.parent / unquote(url.path) if url.path else path)
            target = target.resolve()
            if target.is_dir():
                target /= "index.html"
            label = f"{path.relative_to(site)}:{line}: {value}"
            if not target.is_relative_to(site) or not target.is_file():
                errors.append(f"Missing or out-of-root resource: {label}")
            elif url.fragment and target.suffix.lower() == ".html" and not url.fragment.startswith(":~:"):
                if target not in pages:
                    pages[target] = Page(target)
                if unquote(url.fragment) not in pages[target].ids:
                    errors.append(f"Missing fragment: {label}")
    sitemap = site / "sitemap.xml"
    if not sitemap.is_file():
        errors.append("Missing sitemap.xml")
    else:
        try:
            locations = {node.text for node in ET.parse(sitemap).getroot().findall("{*}url/{*}loc")}
            base = "https://mohammad-neutrino.github.io/"
            for name in expected:
                if name == "404.html":
                    continue
                canonical = "" if name == "index.html" else name.removesuffix("index.html") if name.endswith("/index.html") else name
                if base + canonical not in locations:
                    errors.append(f"Missing sitemap entry: {name}")
        except ET.ParseError as exc:
            errors.append(f"Invalid sitemap XML: {exc}")
    return errors, len(expected), references


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("site", type=Path, nargs="?", default=ROOT / "_site")
    args = parser.parse_args()
    notes = [note["url"] + "index.html" for note in read_notes(ROOT)]
    errors, pages, references = validate(args.site, notes)
    if errors:
        for error in errors:
            print(error)
        return 1
    print(f"Validated {pages} pages and {references} local references, including sitemap entries.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
