#!/usr/bin/env python3
"""Synchronize shared HTML and derive talk/Notes sections before Quarto renders."""
import argparse
from datetime import date, datetime
from hashlib import sha256
from html import escape
import json
from pathlib import Path
import re
import sys
from textwrap import indent
from zoneinfo import ZoneInfo

import yaml
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
PAGES = ('index.html', 'research.html', 'projects.html', 'publications.html', 'talks.html', 'cv.html', '404.html')
MONTHS = ('January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December')
HOME_TALKS = 5
HOME_NOTES = 3


def day(value):
    return value if isinstance(value, date) and not isinstance(value, datetime) else date.fromisoformat(str(value))


def month(d, short=False):
    name = MONTHS[d.month - 1]
    return name[:3] if short else name


def date_label(record):
    if record.get('date_label'):
        return record['date_label']
    start, end = day(record['date']), day(record.get('end_date', record['date']))
    prefix = f'{month(start, True)} {start.day}'
    if start == end:
        return f'{prefix}, {start.year}'
    if start.year != end.year:
        return f'{prefix}, {start.year} – {month(end, True)} {end.day}, {end.year}'
    if start.month != end.month:
        return f'{prefix} – {month(end, True)} {end.day}, {end.year}'
    return f'{prefix}–{end.day}, {start.year}'


def required_string(record, key, context):
    value = record.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f'{context}: missing or invalid {key}')
    return value


def read_talks(root):
    records = json.loads((root / 'data/talks.json').read_text())
    if not isinstance(records, list):
        raise ValueError('data/talks.json must contain an array of records')
    seen = set()
    for record in records:
        key = required_string(record, 'id', 'Talk')
        if key in seen:
            raise ValueError(f'Duplicate talk ID: {key}')
        seen.add(key)
        status = required_string(record, 'status', key)
        if status not in ('scheduled', 'delivered', 'cancelled'):
            raise ValueError(f'{key}: invalid status {status}')
        start = day(required_string(record, 'date', key))
        if day(record.get('end_date', record['date'])) < start:
            raise ValueError(f'{key}: end_date precedes date')
        for field in ('event', 'institution'):
            required_string(record, field, key)
        if status == 'delivered':
            required_string(record, 'title', key)
        if record.get('image'):
            image = Path(required_string(record, 'image', key))
            if image.is_absolute() or '..' in image.parts or image.parts[0] != 'assets' or not (root / image).is_file():
                raise ValueError(f'{key}: invalid or missing image {image}')
            required_string(record, 'image_alt', key)
        for field in ('title', 'date_label', 'home_event', 'home_institution'):
            if field in record:
                required_string(record, field, key)
        if 'pin_home' in record and not isinstance(record['pin_home'], bool):
            raise ValueError(f'{key}: pin_home must be true or false')
    return records


def talk_lists(records, today):
    delivered = sorted((r for r in records if r['status'] == 'delivered'), key=lambda r: (day(r['date']), r['id']), reverse=True)
    if any(day(r.get('end_date', r['date'])) > today for r in delivered):
        raise ValueError('A delivered talk has a future end date; use scheduled until confirmed.')
    upcoming = sorted((r for r in records if r['status'] == 'scheduled' and day(r.get('end_date', r['date'])) >= today), key=lambda r: (day(r['date']), r['id']))
    for r in records:
        if r['status'] == 'scheduled' and day(r.get('end_date', r['date'])) < today:
            print(f"Notice: {r['id']} is past its scheduled date; confirm delivery or cancellation.", file=sys.stderr)
    pins = [r for r in delivered if r.get('pin_home')]
    if len(pins) > HOME_TALKS:
        raise ValueError(f'At most {HOME_TALKS} talks may be pinned on the homepage')
    recent = [r for r in delivered if not r.get('pin_home')][:HOME_TALKS - len(pins)]
    selected = sorted(pins + recent, key=lambda r: (day(r['date']), r['id']), reverse=True)
    return upcoming, delivered, selected


def talk_image(root, record, first):
    if not record.get('image'):
        return '<span class="talk-thumb" aria-hidden="true"></span>'
    source = Path(record['image'])
    with Image.open(root / source) as image:
        width, height = image.size
    previews = []
    for path in (root / 'assets/previews').glob(f'{source.stem}-*.webp'):
        match = re.fullmatch(re.escape(source.stem) + r'-(\d+)\.webp', path.name)
        if match:
            preview_width = int(match[1])
            with Image.open(path) as preview:
                if preview.width != preview_width:
                    raise ValueError(f'Preview width mismatch: {path.name}')
            previews.append((preview_width, path.relative_to(root).as_posix()))
    previews.sort()
    src = previews[0][1] if previews else source.as_posix()
    attrs = f'src="{escape(src)}" alt="{escape(record["image_alt"])}" width="{width}" height="{height}" decoding="async" loading="{"eager" if first else "lazy"}"'
    if len(previews) == 1 and width > previews[0][0]:
        previews.append((width, source.as_posix()))
    if len(previews) > 1:
        srcset = ', '.join(f'{path} {w}w' for w, path in previews)
        attrs += f' srcset="{escape(srcset)}" sizes="(max-width: 800px) calc(100vw - 40px), 270px"'
    return f'<a class="talk-thumb zoomable" href="{escape(source.as_posix())}"><img {attrs}></a>'


def archive_html(root, records):
    blocks = []
    for i, r in enumerate(records):
        blocks.append(f'''<article class="talk-entry">
    {talk_image(root, r, i == 0)}
    <span class="talk-year">{day(r['date']).year}</span>
    <div>
        <h3>{escape(r['title'])}</h3>
        <p>{escape(r['event'])} · <strong>{escape(r['institution'])}</strong></p>
        <span>{escape(date_label(r))}</span>
    </div>
</article>''')
    return '\n'.join(blocks)


def upcoming_html(records):
    if not records:
        return ''
    items = '\n'.join(f'''<article class="upcoming-item">
    <time datetime="{escape(r['date'])}">{escape(date_label(r))}</time>
    <strong>{escape(r['event'])}</strong>
    <span>{escape(r['institution'])}</span>
</article>''' for r in records)
    return f'''<section class="upcoming wrap" aria-label="Upcoming talks and seminars">
    <div class="upcoming-heading">
        <p class="section-kicker">Upcoming</p>
        <h2>Talks &amp; Seminars</h2>
    </div>
    <div class="upcoming-list">
{indent(items, '        ')}
    </div>
</section>'''


def selected_html(records):
    blocks = []
    for r in records:
        d = day(r['date'])
        institution = r.get('home_institution', r['institution'])
        event = r.get('home_event', r['event'])
        blocks.append(f'''<div class="talk-item">
    <strong>{escape(institution)}</strong>
    <span>{escape(event)} · {month(d, True)} {d.year}</span>
</div>''')
    return '\n'.join(blocks)


def read_notes(root):
    notes = []
    for path in sorted((root / 'posts').rglob('index.qmd')):
        rel = path.relative_to(root)
        if any(part.startswith(('_', '.')) for part in rel.parts):
            continue
        match = re.match(r'\A---\s*\n(.*?)\n---\s*(?:\n|$)', path.read_text(), re.S)
        if not match:
            raise ValueError(f'{rel}: missing YAML front matter')
        meta = yaml.safe_load(match[1])
        if not isinstance(meta, dict):
            raise ValueError(f'{rel}: invalid YAML front matter')
        if meta.get('draft', False) is True:
            continue
        if meta.get('draft', False) is not False:
            raise ValueError(f'{rel}: draft must be true or false')
        for field in ('title', 'description'):
            required_string(meta, field, str(rel))
        categories = meta.get('categories') or ['Notes']
        if not isinstance(categories, list) or not all(isinstance(c, str) and c.strip() for c in categories):
            raise ValueError(f'{rel}: categories must be a list of strings')
        notes.append({'title': meta['title'], 'description': meta['description'], 'date': day(meta['date']), 'category': categories[0], 'url': rel.parent.as_posix() + '/'})
    return sorted(notes, key=lambda r: (r['date'], r['url']), reverse=True)


def notes_html(notes):
    blocks = []
    for r in notes[:HOME_NOTES]:
        title, url = escape(r['title']), escape(r['url'])
        d = r['date']
        blocks.append(f'''<article class="home-note-feature">
    <p class="label">{escape(r['category'])} · {month(d)} {d.year}</p>
    <h3><a href="{url}">{title}</a></h3>
    <p>{escape(r['description'])}</p>
    <a class="text-link" href="{url}" aria-label="Read {title}">Read the Note →</a>
</article>''')
    return '\n'.join(blocks)


def replace_region(source, name, content):
    pattern = re.compile(r'^( *)<!-- BEGIN: ' + re.escape(name) + r' -->\n.*?^\1<!-- END: ' + re.escape(name) + r' -->', re.M | re.S)
    matches = list(pattern.finditer(source))
    if len(matches) != 1:
        raise ValueError(f'Expected exactly one generated region: {name}')
    m = matches[0]
    padding = m[1]
    body = indent(content.rstrip(), padding) + '\n' if content.strip() else ''
    return source[:m.start()] + f'{padding}<!-- BEGIN: {name} -->\n{body}{padding}<!-- END: {name} -->' + source[m.end():]


def revision(path):
    return sha256(path.read_bytes()).hexdigest()[:12]


def generate(root, today):
    upcoming, delivered, selected = talk_lists(read_talks(root), today)
    notes = read_notes(root)
    header = (root / 'includes/quarto-header.html').read_text().rstrip()
    footer = (root / 'includes/quarto-footer.html').read_text().rstrip()
    js_rev, css_rev = revision(root / 'site.js'), revision(root / 'styles.css')
    footer = re.sub(r'(/site\.js)(?:\?rev=[a-f0-9]+)?', rf'\g<1>?rev={js_rev}', footer)
    changes = {root / 'includes/quarto-footer.html': footer + '\n'}
    for name in PAGES:
        path = root / name
        source = path.read_text()
        # Static pages already have their own focusable main content target.
        nav = header.removesuffix('\n<div id="note-content-start" tabindex="-1"></div>')
        nav = nav.replace('#note-content-start', '#top' if name == 'index.html' else '#main-content')
        nav = nav.replace(' class="active" aria-current="page"', '')
        if name != '404.html':
            nav = re.sub(r'(<nav\b.*?</nav>)', lambda m: m[1].replace(f'<a href="/{name}"', f'<a class="active" aria-current="page" href="/{name}"'), nav, flags=re.S)
            nav = nav.replace('href="/', 'href="')
        page_footer = footer if name == '404.html' else footer.replace('src="/site.js', 'src="site.js')
        source = replace_region(source, 'shared-header', nav)
        source = replace_region(source, 'shared-footer', page_footer)
        source = re.sub(r'(styles\.css)(?:\?rev=[a-f0-9]+)?', rf'\g<1>?rev={css_rev}', source)
        if name == 'index.html':
            source = replace_region(source, 'upcoming-talks', upcoming_html(upcoming))
            source = replace_region(source, 'selected-talks', selected_html(selected))
            source = replace_region(source, 'recent-notes', notes_html(notes))
        if name == 'talks.html':
            source = replace_region(source, 'delivered-talks', archive_html(root, delivered))
        changes[path] = source
    return changes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Report generated files that need refreshing without writing them')
    parser.add_argument('--as-of', type=date.fromisoformat, default=datetime.now(ZoneInfo('America/Chicago')).date(), help='Override the date for reproducible checks (YYYY-MM-DD)')
    args = parser.parse_args()
    changes = generate(ROOT, args.as_of)
    stale = [path for path, content in changes.items() if path.read_text() != content]
    for path in stale:
        if not args.check:
            path.write_text(changes[path])
        print(('Would update ' if args.check else 'Updated ') + path.relative_to(ROOT).as_posix())
    if not stale:
        print('Generated website sections are up to date.')
    return int(args.check and bool(stale))


if __name__ == '__main__':
    sys.exit(main())
