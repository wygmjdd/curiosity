import datetime as dt
import fcntl
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from scripts import editor, library


ARTICLE = '''+++
title = "我想知道第 {order} 件事"
summary = "这一篇"
part = "问题"
topic = "{topic}"
season = {season}
chapter = {chapter}
order = {order}
related = {{ {other} = "再读这一篇" }}
+++
## 我想知道 {{#question}}
我给自己出了一道题。
```mermaid
flowchart LR
 A["开始"] --> B["结束"]
```
我从开头看到结尾。
## 参考资料 {{#refs}}
[出处](https://example.org/test)
'''


FAKE = r'''
import hashlib
import json
import os
from pathlib import Path
import sys

root = Path(__file__).parent
if Path(sys.argv[0]).name == 'codex':
    assert sys.argv[1] == 'exec' and '--ephemeral' in sys.argv and 'read-only' in sys.argv
    prompt = sys.stdin.read()
else:
    assert sys.argv[1:-1] == ['-p', '--mode', 'ask', '--output-format', 'text']
    prompt = sys.argv[-1]
files = {str(p): hashlib.sha256(p.read_bytes()).hexdigest()
         for d in ('editorial', 'data', 'manuscripts', '.agents') for p in Path(d).rglob('*') if p.is_file()}
assert 'editorial/voice.md' not in files and 'voice.md' not in prompt
assert 'editorial/sources.md' in files and '专业科普' in prompt
assert 'data/ideas.json' in files and 'editorial/prompt.md' in files
assert '## 去 AI 味' in Path('editorial/prompt.md').read_text()
assert Path('humanizer-zh.md').exists() == ('humanizer-zh.md' in prompt)
with (root / 'calls').open('a') as stream:
    print(json.dumps([str(Path.cwd()), prompt, files]), file=stream)
job = json.loads(prompt.splitlines()[0])
mode = os.environ.get('FAKE_MODE')
if job['action'] == 'write':
    print('next-' + str(job['order']))
    print((root / 'sample.md').read_text().format(order=job['order'], other='network', **job['options'][0]))
    if mode == 'interrupted':
        sys.exit(2)
else:
    assert Path('index.md').is_file() and list(Path('diagrams').glob('*.svg'))
    if mode == 'crash':
        sys.exit(3)
    if mode == 'race':
        assert Path('photo.jpg').read_bytes() == b'initial'
        (root / 'manuscripts' / job['slug'] / 'photo.jpg').write_bytes(b'changed')
    evidence = '对照图中次序 https://example.org/test'
    if Path('grid.png').is_file():
        evidence += ' grid.png 的两处标注与正文相符。'
    if Path('photo.jpg').is_file():
        photo = 'old-photo.jpg' if mode == 'skip_photo' else 'photo.jpg'
        evidence += f' 图片出处 https://example.org/photo.jpg，核实 {photo} 与图注相符'
    print(json.dumps(dict(status='revise' if mode == 'revise' else 'approved',
                          sha256='wrong' if mode == 'stale' else job['sha256'],
                          evidence='' if mode == 'empty' else evidence)))
'''


class EditorTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for name in ('scripts', 'editorial', 'data', '.agents/skills/curiosity-plain-zh'):
            shutil.copytree(editor.ROOT / name, self.root / name)
        for name in ('go.mod', 'go.sum'):
            shutil.copyfile(editor.ROOT / name, self.root / name)
        (self.root / 'sample.md').write_text(ARTICLE)
        (self.root / 'reviews').mkdir()
        self.chapters = dict(memory=0, neural=0, roam=0)
        for order in range(1, 16):
            self.add_article(order)
        first = library.record(library.inventory(self.root)[0], dt.date(2026, 1, 5))
        (self.root / 'previous.json').write_text(json.dumps([first]))
        # Keep real model executables off PATH, including when testing the agent alias.
        for name in ('go', 'git', 'python3'):
            (self.root / name).symlink_to(shutil.which(name))
        for name in ('codex', 'agent', 'cursor-agent'):
            cmd = self.root / name
            cmd.write_text('#!/usr/bin/env python3\n' + FAKE)
            cmd.chmod(0o700)
        self.local = self.root / '.local/editor'
        self.result = self.root / 'reviews/next-16.json'

    def add_article(self, order):
        slug = {1: 'network', 15: 'training'}.get(order, f'example-{order}')
        topic = ('roam', 'neural', 'neural', 'memory', 'neural', 'neural', 'memory')[order % 7]
        self.chapters[topic] += 1
        text = ARTICLE.format(order=order, topic=topic, chapter=self.chapters[topic], season=1,
                              other='training' if order == 1 else 'network')
        folder = self.root / 'manuscripts' / slug
        folder.mkdir(parents=True)
        (folder / 'index.md').write_text(text)
        receipt = dict(status='approved', reviewer='测试', evidence='模拟',
                       sha256=library.digest(library.read_files(folder)))
        (self.root / 'reviews' / f'{slug}.json').write_text(json.dumps(receipt))

    def commit_fixture(self):
        for args in (['init', '-q'], ['add', 'manuscripts', 'reviews'],
                     ['-c', 'user.name=editor', '-c', 'user.email=editor@example.org',
                      '-c', 'commit.gpgsign=false', 'commit', '-q', '-m', 'fixture']):
            subprocess.run(['git', *args], cwd=self.root, check=True)

    def cli(self, *args, mode='', success=True):
        source = [] if '--first' in args else ['--previous', 'previous.json']
        result = subprocess.run([sys.executable, 'scripts/editor.py', *source, '--batch', '1', *args],
                                cwd=self.root, capture_output=True, text=True,
                                env=dict(os.environ, PATH=str(self.root), FAKE_MODE=mode))
        self.assertEqual(result.returncode == 0, success, result.stdout + result.stderr)
        return result.stdout + result.stderr

    def calls(self):
        return [json.loads(line) for line in (self.root / 'calls').read_text().splitlines()]

    def test_agent_topic_continues_on_non_roaming_days(self):
        def article(order, chapter):
            text = ARTICLE.format(order=order, topic='agent', chapter=chapter, season=1,
                                  other='network')
            return library.parse(f'agent-{chapter}', {'index.md': text.encode()})

        books = [article(61, 1)]
        self.assertIn(dict(topic='agent', season=1, chapter=2), editor.assignment(books)['options'])
        books.append(article(62, 2))
        self.assertEqual(editor.assignment(books)['options'],
                         [dict(topic='roam', season=1, chapter=1)])

    def test_consciousness_title_identifies_the_source_type(self):
        text = ARTICLE.format(order=76, topic='consciousness', chapter=1, season=1, other='recall')
        for label in ('【科学】', '【故事】'):
            content = text.replace('我想知道第', label + '我想知道第')
            book = library.parse('mind', {'index.md': content.encode()})
            self.assertTrue(book.meta['title'].startswith(label))
        for title in ('我想知道', '【科学】', '【虚构】我想知道', '【故事】【科学】我想知道'):
            with self.assertRaisesRegex(ValueError, '标注'):
                library.parse('mind', {'index.md': text.replace('我想知道第 76 件事', title).encode()})

    def test_stock_and_sessions(self):
        self.assertIn('15 篇', self.cli('--first'))
        self.assertIn('14 篇', self.cli('--dry-run'))
        self.assertFalse((self.root / 'calls').exists())
        self.cli('--engine', 'codex', mode='interrupted', success=False)
        self.assertTrue(list(self.local.glob('write*.partial')))
        self.assertFalse((self.root / 'manuscripts/next-16').exists())
        self.cli('--engine', 'cursor')
        interrupted, writer, reviewer = self.calls()
        self.assertEqual(interrupted[1:], writer[1:])
        self.assertEqual(json.loads(writer[1].splitlines()[0])['options'],
                         [dict(topic='neural', season=1, chapter=10)])
        self.assertNotEqual(writer[0], reviewer[0])
        self.assertEqual(writer[2], reviewer[2])
        self.assertEqual(json.loads(self.result.read_text())['reviewer'], '独立 AI 复核 · cursor')
        self.assertTrue((self.local / 'refill').exists())
        self.assertIn('17', self.cli('--dry-run'))
        self.cli('--batch', '20')
        self.assertEqual(len(library.inventory(self.root)) - 1, 30)
        self.assertFalse((self.local / 'refill').exists())
        self.assertIn('30 篇', self.cli())
        self.assertEqual(len(self.calls()), 33)
        for book in library.inventory(self.root):
            self.assertEqual(book.meta['topic'] == 'roam', book.meta['order'] % 7 == 0)

    def test_plain_writing_skill_reaches_writer_and_reviewer(self):
        skill = '.agents/skills/curiosity-plain-zh/SKILL.md'
        expected = hashlib.sha256((self.root / skill).read_bytes()).hexdigest()
        with patch.dict(os.environ, CODEX_HOME=str(self.root / 'empty-codex-home')):
            self.cli()
        writer, reviewer = self.calls()
        for _, prompt, files in (writer, reviewer):
            self.assertIn(skill, prompt)
            self.assertEqual(files[skill], expected)

    def test_resume_reject_and_recheck(self):
        for mode in ('crash', 'stale', 'empty'):
            self.cli(mode=mode, success=False)
            self.assertFalse(self.result.exists())
        self.cli(mode='revise', success=False)
        self.assertEqual(json.loads(self.result.read_text())['status'], 'revise')
        self.assertEqual(len(library.inventory(self.root)), 15)
        self.assertIn('处理退修', self.cli(success=False))
        self.assertEqual(len(self.calls()), 5)
        folder = self.root / 'manuscripts/next-16'
        with (folder / 'index.md').open('a') as file:
            file.write('\n![方格图](grid.png)\n![输入向量 [0.8, 0.4]](photo.jpg)\n')
            file.write('[原图](https://example.org/photo.jpg)\n')
        (folder / 'grid.png').write_bytes(b'grid')
        self.assertIn('缺少图片 photo.jpg', self.cli(success=False))
        self.assertEqual(len(self.calls()), 5)
        (folder / 'photo.jpg').write_bytes(b'initial')
        self.assertIn('改动', self.cli(mode='race', success=False))
        self.assertEqual(len(library.inventory(self.root)), 15)
        self.assertIn('缺少随文图片 photo.jpg', self.cli(mode='skip_photo', success=False))
        self.assertEqual(json.loads(self.result.read_text())['status'], 'revise')
        (self.root / 'cursor-agent').unlink()
        self.cli('--review', 'next-16', '--engine', 'cursor')
        receipt = json.loads(self.result.read_text())
        self.assertIn('核实 photo.jpg', receipt['evidence'])
        self.assertTrue(library.approved(library.read_files(folder), receipt))
        self.assertFalse((self.local / 'draft.txt').exists())
        (folder / 'photo.jpg').write_bytes(b'new')
        self.assertEqual(len(library.inventory(self.root)), 15)

    def test_locks_paths_and_manifest(self):
        self.local.mkdir(parents=True)
        with (self.local / 'editor.lock').open('a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            self.assertIn('已有备稿任务', self.cli(success=False))
        (self.local / 'draft.txt').write_text('../outside\n+++')
        self.assertIn('无效的中断记录', self.cli(success=False))
        self.assertFalse((self.root / 'outside').exists())
        (self.root / 'previous.json').write_text('[]')
        self.assertIn('发布清单', self.cli(success=False))
        self.assertFalse((self.root / 'calls').exists())

    def test_previous_version_occupies_slot(self):
        last = library.inventory(self.root)[-1]
        previous = library.record(last, dt.date(2026, 1, 5))
        (self.root / 'previous.json').write_text(json.dumps([previous]))
        self.commit_fixture()
        (self.root / 'manuscripts/training/index.md').write_text('修订中')
        self.assertIn("'order': 16", self.cli('--dry-run'))
        self.assertIn("'order': 16", self.cli('--first', '--dry-run'))

    def test_unpublished_anchor_targets(self):
        books = library.inventory(self.root)
        hidden = library.parse('hidden', books.pop(1).files)
        with self.assertRaisesRegex(ValueError, 'hidden#relu'):
            editor.validate_draft(hidden, books, {}, None)
        hidden.body += '\n## 激活函数 {#relu}\n'
        books[0].body += '\n[灰色纸片](book:hidden#grey)\n'
        with self.assertRaisesRegex(ValueError, 'hidden#grey'):
            editor.validate_draft(hidden, books, {}, None)
        hidden.body += '\n## 灰色纸片 {#grey}\n'
        editor.validate_draft(hidden, books, {}, None)

    def test_rejected_revision_occupies_slot(self):
        self.commit_fixture()
        original = library.inventory(self.root)[-1]
        folder = self.root / 'manuscripts/training'
        with (folder / 'index.md').open('a') as file:
            file.write('\n退修中的正文和![照片](photo.jpg)\n')
        (folder / 'photo.jpg').write_bytes(b'new')
        self.assertIn('退修', self.cli('--review', 'training', mode='revise', success=False))
        self.commit_fixture()
        self.cli()
        self.assertTrue(self.result.exists(), '退修后第 15 篇的位置应保留，继续写第 16 篇')
        for _, _, files in self.calls()[1:]:
            self.assertEqual(files['manuscripts/training/index.md'], original.version)
            self.assertNotIn('manuscripts/training/photo.jpg', files)
        (folder / 'photo.jpg').write_bytes(b'fixed')
        self.cli('--review', 'training')
        self.assertEqual([b.meta['order'] for b in library.inventory(self.root)], list(range(1, 17)))

    def test_manual_review_cap(self):
        for order in range(16, 33):
            self.add_article(order)
        receipt = self.root / 'reviews/example-32.json'
        receipt.unlink()
        self.assertIn('30 篇', self.cli('--review', 'example-32', success=False))
        self.assertFalse(receipt.exists())
        self.assertFalse((self.root / 'calls').exists())
        self.cli('--review', 'example-31')
        self.commit_fixture()
        front = self.root / 'manuscripts/network/index.md'
        front.write_text(front.read_text().replace('+++\n', '+++\nrevision = "更正说明"\n', 1))
        self.cli('--review', 'network')
        self.assertEqual(len(self.calls()), 2)
        self.assertEqual(len(library.inventory(self.root)) - 1, 30)
        self.cli('--review', 'example-31', mode='revise', success=False)
        self.assertEqual(len(library.inventory(self.root)) - 1, 29)
        (self.local / 'refill').touch()
        self.cli('--review', 'example-31')
        self.assertEqual(len(library.inventory(self.root)) - 1, 30)
        self.assertFalse((self.local / 'refill').exists())

    def test_no_approved_history(self):
        (self.root / 'reviews/training.json').write_text(json.dumps({'status': 'revise'}))
        self.commit_fixture()
        with patch.object(library, 'ROOT', self.root):
            self.assertIsNone(library.previous_book('training'))
            with self.assertRaisesRegex(ValueError, '找不到上次核准'):
                library.previous_book('training', '0' * 64)
