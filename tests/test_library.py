import datetime as dt
import unittest
from unittest.mock import patch

from scripts.library import Book, approved, digest, record, select, validate_manifest, visible


def sample(slug, order, chapter, topic='neural', season=1):
    fields = dict(topic=topic, order=order, chapter=chapter, season=season)
    return Book(slug, fields, '', {'index.md': slug.encode()})


class LibraryTest(unittest.TestCase):
    def setUp(self):
        self.saturday = dt.date(2026, 12, 26)
        self.sunday = dt.date(2026, 12, 27)
        self.monday = dt.date(2026, 12, 28)
        self.books = [sample('network', 1, 1), sample('pixels', 2, 2),
                      sample('whale', 7, 1, 'roam'), sample('sky', 14, 2, 'roam')]

    def test_schedule(self):
        first = select(self.books, [], self.saturday)
        self.assertEqual([x['id'] for x in first], ['network'])
        self.assertEqual(select(self.books, first, self.saturday), first)
        sunday = select(self.books, first, self.sunday)
        self.assertEqual([x['id'] for x in sunday], ['network', 'whale'])
        last = select(self.books, sunday, self.monday)
        self.assertEqual([x['id'] for x in last], ['network', 'whale', 'pixels'])
        self.assertEqual(select(self.books, last, self.monday), last)
        self.assertEqual(select(self.books, [], self.sunday), [])
        self.assertEqual(select(self.books[:2], first, self.sunday), first)
        # A missed Sunday cannot occupy Monday's slot.
        self.assertEqual(select(self.books, first, self.monday)[-1]['id'], 'pixels')
        self.assertEqual(select([sample('network', 1, 1), sample('third', 3, 3)],
                                first, self.monday), first)

    def test_season_opener_waits_for_finale(self):
        training = sample('training', 15, 9)
        previous = [record(training, self.saturday)]
        books = [training, sample('images', 17, 1, season=2)]
        self.assertEqual(select(books, previous, self.monday), previous)
        books.extend([sample('memory', 18, 1, 'memory'), self.books[2]])
        self.assertEqual(select(books, previous, self.monday)[-1]['id'], 'memory')
        self.assertEqual(select(books, previous, self.sunday)[-1]['id'], 'whale')
        books.append(sample('finale', 16, 10))
        closed = select(books, previous, self.monday)
        self.assertEqual(closed[-1]['id'], 'finale')
        tuesday = self.monday + dt.timedelta(days=1)
        self.assertEqual(select(books, closed, tuesday)[-1]['id'], 'images')

    def test_season_with_no_planned_length(self):
        memory = sample('memory', 3, 1, 'memory')
        next_book = sample('recall', 4, 1, 'memory', season=2)
        previous = [record(memory, self.saturday)]
        self.assertEqual(select([memory, next_book], previous, self.monday)[-1]['id'], 'recall')

    def test_revision(self):
        files = {'index.md': b'v1', 'pic.jpg': b'a'}
        version = digest(files)
        receipt = dict(status='approved', sha256=version, evidence='核实来源', reviewer='复核人')
        self.assertTrue(approved(files, receipt))
        for key in files:
            self.assertNotEqual(version, digest({**files, key: b'x'}))
            self.assertFalse(approved({**files, key: b'x'}, receipt))
        first = select(self.books, [], self.saturday)
        for invalid in [[], [*first, *first], [{**first[0], 'id': '../private'}],
                        [{**first[0], 'date': '20261226'}]]:
            with self.assertRaises(ValueError):
                validate_manifest(invalid, self.monday)
        with self.assertRaises(ValueError):
            validate_manifest(first, dt.date(2026, 12, 1))
        self.assertEqual(select([], first, self.monday), first)

    def test_keep_published_revision(self):
        first = select(self.books, [], self.saturday)
        old = self.books[0]
        with patch('scripts.library.previous_book', return_value=old):
            view = visible(self.books[1:], first, self.saturday, False)
            self.assertEqual(view, [(old, first[0])])
            revised = sample('network', 1, 1)
            revised.files['index.md'] = b'new version'
            with self.assertRaises(ValueError):
                visible([revised], first, self.monday, False)
            revised.meta['revision'] = '纠正算式'
            self.assertEqual(visible([revised], first, self.saturday, False), [(old, first[0])])
            updated = visible([revised], first, self.monday, False)
            self.assertEqual(updated[0][1]['date'], first[0]['date'])
            self.assertEqual(updated[0][1]['version'], revised.version)

    def test_missed_saturday(self):
        friday = self.saturday - dt.timedelta(days=1)
        published = select(self.books, [], friday)
        # The Saturday build failed, so Sunday's starting point is still Friday.
        sunday = select(self.books, published, self.sunday)
        self.assertEqual([row['id'] for row in sunday], ['network', 'whale'])
        monday = select(self.books, sunday, self.monday)
        self.assertEqual(monday[-1], select(self.books, published, self.monday)[-1])
