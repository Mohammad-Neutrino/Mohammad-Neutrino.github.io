"""Regression tests for the build-time website generator."""
import json
from datetime import date
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest

from generate_site import ROOT, archive_html, date_label, generate, notes_html, read_notes, read_talks, replace_region, selected_html, talk_lists, upcoming_html


class WebsiteGeneratorTests(unittest.TestCase):
    def setUp(self):
        self.records = read_talks(ROOT)

    def test_current_data(self):
        # Use a date after all explicitly delivered records, before the next
        # scheduled event where possible. Do not depend on today's date.
        last = max(date.fromisoformat(r.get('end_date', r['date'])) for r in self.records if r['status'] == 'delivered')
        upcoming, delivered, selected = talk_lists(self.records, last)
        self.assertEqual(len(delivered), sum(r['status'] == 'delivered' for r in self.records))
        self.assertLessEqual(len(selected), 5)
        self.assertTrue(all(r in selected for r in delivered if r.get('pin_home')))
        self.assertTrue(all(r['status'] == 'scheduled' for r in upcoming))
        self.assertEqual(delivered, sorted(delivered, key=lambda r: (r['date'], r['id']), reverse=True))

    def test_scheduled_does_not_become_delivered(self):
        record = dict(id='sample', status='scheduled', date='2027-03-01', institution='Example University', event='Seminar')
        upcoming, delivered, selected = talk_lists([record], date(2027, 2, 1))
        self.assertEqual(upcoming, [record])
        self.assertEqual(delivered, [])
        self.assertIn('Example University', upcoming_html(upcoming))
        self.assertEqual(talk_lists([record], date(2027, 3, 2)), ([], [], []))
        record.update(status='delivered', title='Research & Science')
        upcoming, delivered, selected = talk_lists([record], date(2027, 3, 2))
        self.assertEqual(upcoming_html(upcoming), '')
        self.assertIn('Research &amp; Science', archive_html(ROOT, delivered))
        self.assertIn('Example University', selected_html(selected))
        self.assertIn('aria-hidden="true"', archive_html(ROOT, delivered))
        record['status'] = 'cancelled'
        self.assertEqual(talk_lists([record], date(2027, 3, 2)), ([], [], []))

    def test_future_delivery_rejected(self):
        record = dict(id='future', status='delivered', date='2030-01-01', title='Future talk')
        with self.assertRaises(ValueError):
            talk_lists([record], date(2027, 1, 1))

    def test_multi_day_dates(self):
        self.assertEqual(date_label({'date': '2024-07-02', 'end_date': '2024-07-05'}), 'Jul 2–5, 2024')
        self.assertEqual(date_label({'date': '2026-12-01', 'date_label': 'Dec 1 & 3, 2026'}), 'Dec 1 & 3, 2026')

    def test_notes_order_and_draft_exclusion(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            for name, day, draft in [('one', '2026-01-01', False), ('two', '2026-02-01', False), ('three', '2026-03-01', False), ('four', '2026-04-01', False), ('draft', '2026-05-01', True), ('_template', '2026-06-01', False)]:
                path = root / 'posts' / name / 'index.qmd'
                path.parent.mkdir(parents=True)
                path.write_text(f'---\ntitle: "{name} & science"\ndate: {day}\ndescription: "Test description"\ncategories: [Physics]\ndraft: {str(draft).lower()}\n---\nTest\n')
            notes = read_notes(root)
            self.assertEqual([r['title'] for r in notes], [n + ' & science' for n in ('four', 'three', 'two', 'one')])
            result = notes_html(notes)
            self.assertEqual(result.count('class="home-note-feature"'), 3)
            self.assertIn('four &amp; science', result)
            self.assertNotIn('one &amp; science', result)
            self.assertNotIn('draft &amp; science', result)

    def test_markers_idempotent_and_unique(self):
        source = 'before\n    <!-- BEGIN: sample -->\n    old\n    <!-- END: sample -->\nafter'
        updated = replace_region(source, 'sample', 'new\n    nested')
        self.assertEqual(updated, replace_region(updated, 'sample', 'new\n    nested'))
        self.assertIn('    new\n        nested', updated)
        with self.assertRaises(ValueError):
            replace_region(source, 'missing', 'new')
        with self.assertRaises(ValueError):
            replace_region(source + '\n' + source, 'sample', 'new')

    def test_new_talk_and_note_propagate_through_generation(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            for name in ('data', 'includes', 'posts'):
                shutil.copytree(ROOT / name, root / name)
            (root / 'assets').symlink_to(ROOT / 'assets', target_is_directory=True)
            for name in ('index.html', 'research.html', 'projects.html', 'publications.html', 'talks.html', 'cv.html', '404.html', 'styles.css', 'site.js'):
                shutil.copy2(ROOT / name, root / name)
            records = read_talks(root)
            last = max(date.fromisoformat(r.get('end_date', r['date'])) for r in records if r['status'] == 'delivered')
            # Create a synthetic record later than every existing record.
            future = date(max(last.year, max(date.fromisoformat(r['date']).year for r in records)) + 1, 1, 1)
            sample = dict(id='integration-test-talk', status='scheduled', date=future.isoformat(), institution='Integration University', event='Integration Seminar')
            records.append(sample)
            path = root / 'data/talks.json'
            path.write_text(json.dumps(records))
            outputs = generate(root, last)
            self.assertIn('Integration Seminar', outputs[root / 'index.html'])
            self.assertNotIn('Integration University', outputs[root / 'talks.html'])
            sample.update(status='delivered', title='Integration & Science')
            path.write_text(json.dumps(records))
            post = root / 'posts' / 'integration-test' / 'index.qmd'
            post.parent.mkdir()
            post.write_text(f'---\ntitle: "Integration Note"\ndate: {future.isoformat()}\ndescription: "Generated from metadata."\ncategories: [Physics]\ndraft: false\n---\nContent\n')
            outputs = generate(root, future)
            self.assertIn('Integration &amp; Science', outputs[root / 'talks.html'])
            self.assertIn('Integration University', outputs[root / 'index.html'])
            self.assertIn('Integration Note', outputs[root / 'index.html'])
            self.assertNotIn('class="upcoming wrap"', outputs[root / 'index.html'])
            self.assertEqual(outputs[root / 'index.html'].count('class="home-note-feature"'), 3)
            # Confirm the shared templates propagate as well.
            header = root / 'includes/quarto-header.html'
            header.write_text(header.read_text().replace('>Projects</a>', '>Software</a>'))
            outputs = generate(root, future)
            for name in ('index.html', 'research.html', 'projects.html', 'publications.html', 'talks.html', 'cv.html', '404.html'):
                self.assertIn('>Software</a>', outputs[root / name])

    def test_all_pages_generate(self):
        last = max(date.fromisoformat(r.get('end_date', r['date'])) for r in self.records if r['status'] == 'delivered')
        outputs = generate(ROOT, last)
        self.assertEqual(len(outputs), 8)
        for path, content in outputs.items():
            if path.name in ('quarto-footer.html', '404.html'):
                continue
            self.assertIn('class="active" aria-current="page"', content)
            self.assertEqual(content.count('id="primary-navigation"'), 1)
            self.assertEqual(content.count('id="lightbox"'), 1)
        self.assertIn('href="/index.html"', outputs[ROOT / '404.html'])


if __name__ == '__main__':
    unittest.main()
