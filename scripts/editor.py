"""Replenish the local queue and review exact manuscript versions in fresh sessions."""

import argparse
import fcntl
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from urllib.request import Request, urlopen

if __package__:
    from . import diagrams, library
else:
    import diagrams
    import library

ROOT = library.ROOT
LOCAL = ROOT / '.local/editor'
PENDING = LOCAL / 'draft.txt'
REFILL = LOCAL / 'refill'
MATERIAL = ('editorial/prompt.md', 'editorial/season.md', 'editorial/sources.md',
            'data/ideas.json', 'data/topics.json', '.agents/skills/curiosity-plain-zh/SKILL.md')


def published(source):
    if source is None:
        return {}
    if source.startswith('https://'):
        with urlopen(Request(source, headers={'Cache-Control': 'no-cache'}), timeout=25) as response:
            rows = json.load(response)
    else:
        rows = json.loads(Path(source).read_text())
    return {r['id']: r['version'] for r in library.validate_manifest(rows, library.today())}


def assignment(books):
    order = max((b.meta['order'] for b in books), default=0) + 1
    topics = [t for t in library.TOPICS if t != 'roam'] if order % 7 else ['roam']
    if order == 1 or order == 16 and any(b.slug == 'training' for b in books):
        topics = ['neural']
    options = []
    for topic in topics:
        season, chapter = max(((b.meta['season'], b.meta['chapter']) for b in books
                               if b.meta['topic'] == topic), default=(1, 0))
        if chapter == library.SEASON_ENDS.get((topic, season)):
            season, chapter = season + 1, 0
        options.append(dict(topic=topic, season=season, chapter=chapter + 1))
    return dict(action='write', order=order, options=options)


def run_session(engine, task, books, article=None):
    with tempfile.TemporaryDirectory() as tmp:
        workspace = Path(tmp)
        for name in MATERIAL:
            target = workspace / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, target)
        for book in books:
            folder = workspace / 'manuscripts' / book.slug
            folder.mkdir(parents=True)
            (folder / 'index.md').write_bytes(book.files['index.md'])
        prompt = json.dumps(task, ensure_ascii=False) + '\n'
        prompt += '请先通读 ' + '、'.join(MATERIAL) + '。按专业科普标准写作和复核。\n'
        prompt += '旧稿仅供核对知识衔接和站内引用。引用博客须注明出处，禁止模仿博主的口吻。\n'
        humanizer = Path.home() / '.agents/skills/humanizer-zh/SKILL.md'
        if humanizer.is_file():
            shutil.copyfile(humanizer, workspace / 'humanizer-zh.md')
            prompt += '按 humanizer-zh.md 去 AI 味，保留术语、证据、限定条件和专业语气。\n'
        if article:
            for name, data in article.files.items():
                (workspace / name).write_bytes(data)
            charts = diagrams.FENCE.findall(article.body)
            pictures = diagrams.render(set(charts) | {diagrams.compact(c) for c in charts},
                                       LOCAL / 'diagrams')
            (workspace / 'diagrams').mkdir()
            for svg in pictures.values():
                shutil.copyfile(svg, workspace / 'diagrams' / svg.name)
            prompt += '独立复核 index.md，检查哪些地方还缺图，查看 diagrams/ 下的渲染图。'
            prompt += '随文图片逐张打开，在 evidence 中写出文件名和核对结果。只交复核 JSON。'
        else:
            prompt += '写稿。列提纲时选出最难靠文字想清楚的一步，按编辑指引配图。'
            prompt += 'order 按任务取值，从 options 选一组专题和篇序。首篇标识用 network。只交标识和稿件。'
        prompt += '\n已有目录\n' + '\n'.join(f'{b.slug} {b.meta["title"]}' for b in books)
        if engine == 'codex':
            cmd = ['codex', 'exec', '--ephemeral', '--skip-git-repo-check', '--no-read-memories',
                   '--sandbox', 'read-only', '--web-search', 'live', '-']
        else:
            cmd = [shutil.which('cursor-agent') or 'agent', '-p', '--mode', 'ask',
                   '--output-format', 'text', prompt]
        with tempfile.NamedTemporaryFile('w', dir=LOCAL, delete=False, prefix=task['action'],
                                         suffix='.partial') as stream:
            output = Path(stream.name)
            result = subprocess.run(cmd, cwd=workspace, text=True, stdout=stream,
                                    input=prompt if engine == 'codex' else '', timeout=1800)
        if result.returncode:
            raise ValueError(f'{engine} 运行失败，输出保存在 {output}')
        return output


def validate_draft(book, books, previous, task):
    fields = ('topic', 'season', 'chapter')
    for other in books:
        if (other.meta['order'] == book.meta['order'] or
                all(other.meta[k] == book.meta[k] for k in fields)):
            raise ValueError(f'与 {other.slug} 篇序重复')
    if book.slug in previous and previous[book.slug] != book.version:
        old = library.previous_book(book.slug, previous[book.slug])
        if (not book.meta.get('revision') or old.anchors.keys() - book.anchors.keys()
                or any(book.meta[k] != old.meta[k] for k in fields)):
            raise ValueError('订正已发稿须保留锚点、篇序并写 revision')
    if task:
        if (book.meta['order'] != task['order'] or task['order'] == 1 and book.slug != 'network'
                or {k: book.meta[k] for k in fields} not in task['options']):
            raise ValueError(f'请按本次选题调整扉页 {task}')
    by_id = {b.slug: b for b in books}
    for _, target, anchor in library.CROSS_LINK.findall(book.body):
        if target not in by_id or anchor and anchor not in by_id[target].anchors:
            raise ValueError(f'请核对站内链接 {target} {anchor}')
    if books and book.meta['related'].keys() - by_id.keys():
        raise ValueError('请从已有目录选择推荐目标')
    anchors = book.anchors
    for other in books:
        for _, target, anchor in library.CROSS_LINK.findall(other.body):
            if target == book.slug and anchor and anchor not in anchors:
                raise ValueError(f'{other.slug} 引用的小节不存在 {target}#{anchor}')
    topics = json.loads((ROOT / 'data/topics.json').read_text())
    for topic in topics.values():
        for _, _, nodes in topic.get('branches', []):
            for _, link in nodes:
                target, _, anchor = link.partition('#')
                if target == book.slug and anchor and anchor not in anchors:
                    raise ValueError(f'知识地图引用的小节不存在 {link}')


def review(engine, book, books):
    task = dict(action='review', slug=book.slug, sha256=book.version)
    output = run_session(engine, task, books, book)
    result = json.loads(output.read_text())
    if (not isinstance(result, dict) or result.get('sha256') != book.version
            or result.get('status') not in ('approved', 'revise')
            or not isinstance(result.get('evidence'), str)
            or not re.search(r'[\u3400-\u9fff]', result['evidence'])):
        raise ValueError(f'复核结果缺少版本、结论或中文证据，请检查 {output}')
    result = dict(status=result['status'], evidence=result['evidence'], sha256=book.version,
                  reviewer=f'独立 AI 复核 · {engine}')
    if result['status'] == 'approved':
        links = re.findall(r'https://[^\s)]+', book.body.split('{#refs}')[-1])
        if not any(link in result['evidence'] for link in links):
            raise ValueError('复核证据须注明参考资料原始链接')
        notes = re.sub(r'https?://[^\s，。；、）)]+', ' ', result['evidence'])
        names = re.findall(r'[\w-]+(?:\.[\w-]+)+', notes, re.ASCII)
        missing = book.files.keys() - {'index.md'} - set(names)
        if missing:
            raise ValueError(f'复核证据缺少随文图片 {"、".join(sorted(missing))} 的核对记录，请检查 {output}')
    receipt = ROOT / 'reviews' / f'{book.slug}.json'
    receipt.parent.mkdir(exist_ok=True)
    library.BUILD.mkdir(exist_ok=True)
    with (library.BUILD / 'build.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if library.read_files(ROOT / 'manuscripts' / book.slug) != book.files:
            raise ValueError('复核期间稿件或附件有改动，请重审')
        output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
        output.replace(receipt)
    if not library.approved(book.files, result):
        raise ValueError(f'退修 {book.slug}，见 {receipt}')
    print(f'本地核准，待推送 manuscripts/{book.slug}/ 和 reviews/{book.slug}.json')


def load_book(slug):
    folder = ROOT / 'manuscripts' / slug
    if not re.fullmatch(library.SLUG, slug) or folder.is_symlink():
        raise ValueError('稿件标识或路径无效')
    return library.parse(slug, library.read_files(folder))


def draft(engine, books, previous):
    output = run_session(engine, assignment(books), books)
    slug, _, content = output.read_text().partition('\n')
    if (not re.fullmatch(library.SLUG, slug) or not content.strip()
            or (ROOT / 'manuscripts' / slug).exists() or slug in previous
            or (ROOT / 'reviews' / f'{slug}.json').exists()):
        raise ValueError(f'标识重复或输出不完整，请检查 {output}')
    output.replace(PENDING)
    return slug


def restore(slug):
    folder = ROOT / 'manuscripts' / slug
    if not folder.exists():
        with tempfile.TemporaryDirectory(dir=LOCAL) as tmp:
            draft = Path(tmp) / slug
            draft.mkdir()
            (draft / 'index.md').write_text(PENDING.read_text().partition('\n')[2])
            draft.rename(folder)


def reserved(books, previous, reviewing):
    # A revision keeps its original slot. Only the approved Git copy may enter a session.
    occupied = {book.slug for book in books}
    for slug in sorted(previous.keys() - occupied):
        yield library.previous_book(slug, previous[slug])
    for receipt in sorted((ROOT / 'reviews').glob('*.json')):
        slug = receipt.stem
        if slug in occupied or slug in previous or slug == reviewing:
            continue
        if not re.fullmatch(library.SLUG, slug) or not (ROOT / 'manuscripts' / slug).is_dir():
            continue
        record = json.loads(receipt.read_text())
        if isinstance(record, dict) and record.get('status') == 'approved':
            yield library.previous_book(slug, record['sha256'])
        elif isinstance(record, dict) and record.get('status') == 'revise':
            old = library.previous_book(slug)
            if old:
                yield old


def edit(args):
    previous = published(args.previous)
    batch = 1 if args.review else args.batch
    for remaining in range(batch, -1, -1):
        books = library.inventory()
        approved = {b.slug for b in books}
        stock = len(approved - previous.keys())
        pending = PENDING.read_text().partition('\n')[0] if PENDING.exists() else None
        if pending is not None and not re.fullmatch(library.SLUG, pending):
            raise ValueError(f'无效的中断记录 {PENDING}')
        if pending in approved:
            if not args.dry_run:
                PENDING.unlink()
            pending = None
        if stock >= 30 and not args.dry_run:
            REFILL.unlink(missing_ok=True)
        if not remaining:
            break
        print(f'已核准待发 {stock} 篇')
        if stock >= 30 and args.review and args.review not in approved and args.review not in previous:
            raise ValueError('库存已满 30 篇，请在下一篇发布后再核准新稿')
        if not args.review and (stock >= 30 or stock >= 15 and not REFILL.exists() and not pending):
            return
        books.extend(reserved(books, previous, args.review or pending))
        if args.dry_run:
            if args.review or pending:
                print('待复核', args.review or pending)
            else:
                print(assignment(books))
            return
        if stock < 15 and not args.review:
            REFILL.touch()
        if not args.review and not pending:
            pending = draft(args.engine, books, previous)
        slug = args.review or pending
        if slug == pending:
            restore(slug)
        print(f'待审 manuscripts/{slug}/index.md')
        article = load_book(slug)
        receipt = ROOT / 'reviews' / f'{slug}.json'
        if not args.review and receipt.exists():
            verdict = json.loads(receipt.read_text())
            if verdict.get('status') == 'revise' and verdict.get('sha256') == article.version:
                raise ValueError(f'请先处理退修 {receipt}')
        others = [b for b in books if b.slug != slug]
        validate_draft(article, others, previous, assignment(others) if slug == pending else None)
        review(args.engine, article, others)
        if slug == pending:
            PENDING.unlink()


def main():
    parser = argparse.ArgumentParser(description='好奇心图书馆本地备稿')
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument('--first', action='store_true', help='尚未首发')
    source.add_argument('--previous', help='最近发布的 releases.json 本地路径或 HTTPS 地址')
    parser.add_argument('--engine', choices=('codex', 'cursor'), default='codex')
    parser.add_argument('--batch', type=int, default=3)
    parser.add_argument('--review', metavar='SLUG', help='只复核这一篇')
    parser.add_argument('--dry-run', action='store_true', help='只看库存和计划')
    args = parser.parse_args()
    if args.batch < 1:
        parser.error('--batch 请填正整数')
    if args.dry_run:
        return edit(args)
    LOCAL.mkdir(parents=True, exist_ok=True)
    with (LOCAL / 'editor.lock').open('a') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            parser.error('已有备稿任务在运行')
        edit(args)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        sys.exit(str(error))
