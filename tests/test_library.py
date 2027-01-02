import datetime as dt
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

from scripts import weekly
from scripts.library import (Book, approved, digest, home_details, record, select, validate_manifest,
                             visible, weekly_issues)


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

    def test_home_details(self):
        body = '''## 预测 {#predict}
![个人照片](fog.jpg)
![计算流程](abcd.svg)
[正文链接](https://example.org/body)
## 像素 {#pixels}
![两格 [0.8, 0.4]](three.png)
## 参考资料 {#refs}
[图源](https://blog.biyego.com/notes/)
[数据](https://example.org/data)
[教材](https://example.org/book_(2026))
[论文](https://example.org/paper)
'''
        details = home_details(body)
        self.assertEqual(details['cover'], dict(file='three.png', alt='两格 [0.8, 0.4]', section='pixels'))
        self.assertEqual(details['sources'], [dict(title='数据', url='https://example.org/data'),
                                             dict(title='教材', url='https://example.org/book_(2026)')])
        flow = home_details(body.split('## 像素')[0])
        self.assertEqual(flow['sources'], [])
        self.assertEqual(flow['cover'], dict(file='abcd.svg', alt='计算流程', section='predict'))

    def test_publish_all_topics_in_order_on_any_day(self):
        for day in (self.sunday, self.monday):
            rows = select(self.books[::-1], [], day)
            self.assertEqual(rows, [record(b, day) for b in self.books])
            self.assertEqual(validate_manifest(rows, day), rows)
            self.assertEqual(select(self.books, rows, day), rows)

    def test_same_day_batch_keeps_existing_dates_and_survives_rebuild(self):
        previous = [record(self.books[0], self.saturday), record(self.books[1], self.sunday)]
        expected = previous + [record(b, self.sunday) for b in self.books[2:]]
        rows = [r for _, r in visible(self.books, previous, self.sunday, False)]
        self.assertEqual(rows, expected)
        self.assertEqual(select(self.books, validate_manifest(rows, self.monday), self.monday), rows)
        with self.assertRaises(ValueError):
            validate_manifest(rows[::-1], self.monday)

    def test_season_opener_waits_for_finale(self):
        training = sample('training', 15, 9)
        previous = [record(training, self.saturday)]
        books = [training, sample('images', 17, 1, season=2)]
        self.assertEqual(select(books, previous, self.monday), previous)
        books.extend([sample('memory', 18, 1, 'memory'), self.books[2]])
        self.assertEqual([r['id'] for r in select(books, previous, self.monday)],
                         ['training', 'whale', 'memory'])
        books.append(sample('finale', 16, 10))
        closed = select(books, previous, self.monday)
        self.assertEqual([r['id'] for r in closed],
                         ['training', 'whale', 'finale', 'images', 'memory'])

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

    def test_publish_approved_revision_even_on_first_day(self):
        first = [record(self.books[0], self.saturday)]
        old = self.books[0]
        with patch('scripts.library.previous_book', return_value=old):
            view = visible(self.books[1:], first, self.saturday, False)
            self.assertEqual(view[0], (old, first[0]))
            self.assertEqual([b for b, _ in view], self.books)
            revised = sample('network', 1, 1)
            revised.files['index.md'] = b'new version'
            for day in (self.saturday, self.monday):
                with self.assertRaisesRegex(ValueError, '说明'):
                    visible([revised], first, day, False)
            revised.meta['revision'] = '纠正算式'
            expected = record(revised, self.saturday)
            for day in (self.saturday, self.monday):
                self.assertEqual(visible([revised], first, day, False), [(revised, expected)])
            self.assertEqual(visible([revised], [expected], self.saturday, False), [(revised, expected)])

    def test_gap_holds_only_the_dependent_chapters(self):
        books = [self.books[0], sample('third', 3, 3), *self.books[2:]]
        rows = select(books, [], self.monday)
        self.assertEqual([r['id'] for r in rows], ['network', 'whale', 'sky'])
        rows = select([*books, self.books[1]], rows, self.monday)
        self.assertEqual([r['id'] for r in rows[-2:]], ['pixels', 'third'])

    def test_weekly_only_selects_listed_issues_by_day(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'data').mkdir()
            reports = root / 'ai-curiosity'
            reports.mkdir()
            (reports / '2026-12-20.md').write_text('未选用的素材')
            issue = reports / '2026-12-27.md'
            issue.write_text('## 一、先看这几件事\n[原文](https://example.org/)\n'
                             '## 二、候选素材\n## 三、深读与实践建议\n## 四、覆盖与缺口\n')
            info = {'title': '本周发布', 'summary': '本周摘要'}
            (root / 'data/weekly.json').write_text(json.dumps({'2026-12-27': info}))
            self.assertEqual(weekly_issues(self.saturday, root), {})
            self.assertEqual(weekly_issues(self.sunday, root),
                             {'2026-12-27': dict(info, body=issue.read_text())})
            self.assertIn('## 二、候选素材', issue.read_text())
            issue.write_text('## 一、先看这几件事\n草稿')
            with self.assertRaises(ValueError):
                weekly_issues(self.monday, root)

    def test_sunday_dispatch_survives_push_rebuild(self):
        stamp = self.sunday.isoformat()
        issue = dict(title='本周有什么变化？', summary='本周摘要', body=(
            '本周采集截至周日 20:30（北京时间）。\n'
            '## 一、先看这几件事\n[要点](https://example.org/news)\n'
            '## 二、候选素材\n'
            '| 类别 | 项目或事件 | 具体变化 | 实践方向 | 日期／状态 | 来源 |\n'
            '| --- | --- | --- | --- | --- | --- |\n'
            '| 工具与开源 | 工具 | 新版 | 试用 | 12/27 | [项目](https://example.org/tool) |\n'
            '## 三、深读与实践建议\n[实践](https://example.org/test)\n'
            '## 四、覆盖与缺口\n资料范围\n'))
        incoming = {stamp: issue}
        with tempfile.TemporaryDirectory() as tmp:
            event = Path(tmp) / 'event.json'
            event.write_text(json.dumps({'inputs': {'weekly': json.dumps(incoming)}}))
            with patch.dict(os.environ, GITHUB_EVENT_NAME='workflow_dispatch', GITHUB_EVENT_PATH=str(event)):
                with patch.object(weekly, 'published', return_value={}):
                    archive = weekly_issues(self.sunday, online=True)
                self.assertEqual(archive[stamp], issue)
                with patch.object(weekly, 'published', return_value=archive.copy()):
                    self.assertEqual(weekly_issues(self.sunday, online=True), archive)
                    os.environ['GITHUB_EVENT_NAME'] = 'push'
                    self.assertEqual(weekly_issues(self.monday, online=True), archive)
        with self.assertRaisesRegex(ValueError, '不同'):
            weekly.merge(archive, json.dumps({stamp: dict(issue, title='覆盖旧稿')}), self.sunday)
        with self.assertRaisesRegex(ValueError, '周日'):
            weekly.merge({}, json.dumps(incoming), self.saturday)
        missing_source = issue['body'].replace('[项目](https://example.org/tool)', '无来源')
        with self.assertRaisesRegex(ValueError, 'HTTPS'):
            weekly.validate_submission(stamp, dict(issue, body=missing_source), self.sunday)

    def test_weekly_archive_cannot_disappear(self):
        missing = HTTPError('https://ai.biyego.com/weekly.json', 404, 'Not found', {}, None)
        with patch.object(weekly, 'read_site', side_effect=[[{'url': '/read/network/'}], missing]):
            self.assertEqual(weekly.published(), {})
        pages = [{'url': '/weekly/2026-12-27/'}]
        with patch.object(weekly, 'read_site', side_effect=[pages, missing]), self.assertRaises(HTTPError):
            weekly.published()
        with patch.object(weekly, 'read_site', side_effect=[pages, {}]), self.assertRaises(ValueError):
            weekly.published()
