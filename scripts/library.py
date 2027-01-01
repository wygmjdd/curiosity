"""Build the approved reading copy or advance the public journal by one day."""

import argparse
import datetime as dt
import fcntl
import hashlib
import json
import math
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
from dataclasses import dataclass
from zoneinfo import ZoneInfo

if __package__:
    from . import diagrams, check, weekly
else:
    import diagrams
    import check
    import weekly

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / '.build'
SLUG = r'[a-z][a-z0-9-]*'
HEADING = re.compile(r'^## (.+?) \{#(' + SLUG + r')\}$', re.M)
CROSS_LINK = re.compile(r'\[([^\]\n]+)\]\(book:(' + SLUG + r')(?:#(' + SLUG + r'))?\)')
ASSET = re.compile(r'[a-z0-9-]+\.(jpg|jpeg|png|webp)')
TOPICS = ('neural', 'memory', 'agent', 'roam')
SEASON_ENDS = {('neural', 1): 10}


def today():
    return dt.datetime.now(ZoneInfo('Asia/Shanghai')).date()


def digest(files):
    if set(files) == {'index.md'}:
        return hashlib.sha256(files['index.md']).hexdigest()
    hashes = {name: hashlib.sha256(data).hexdigest() for name, data in files.items()}
    return hashlib.sha256(json.dumps(hashes, sort_keys=True).encode()).hexdigest()


@dataclass
class Book:
    slug: str
    meta: dict
    body: str
    files: dict

    @property
    def version(self):
        return digest(self.files)

    @property
    def anchors(self):
        return {anchor: title for title, anchor in HEADING.findall(self.body)}


def parse(slug, files):
    if not re.fullmatch(SLUG, slug):
        raise ValueError('文章标识无效')
    head, fields, body = files['index.md'].decode().split('+++', 2)
    if head or not body.startswith('\n'):
        raise ValueError(f'{slug} 扉页格式不正确')
    meta = tomllib.loads(fields)
    article = Book(slug, meta, body, files)
    for name in ('title', 'summary', 'part'):
        if not isinstance(meta.get(name), str) or not meta[name].strip():
            raise ValueError(f'{slug} 缺少 {name}')
    for name in ('order', 'chapter', 'season'):
        if type(meta.get(name)) is not int or meta[name] < 1:
            raise ValueError(f'{slug} 无效的 {name}')
    related = meta.get('related')
    if meta.get('topic') not in TOPICS or not isinstance(related, dict) or not related:
        raise ValueError(f'{slug} 检查专题与推荐')
    if any(not re.fullmatch(SLUG, key) or key == slug or not isinstance(reason, str)
           or not reason.strip() for key, reason in related.items()):
        raise ValueError(f'{slug} 推荐须有目标和理由')
    if (len(article.anchors) != len(re.findall('^## ', body, re.M)) or 'refs' not in article.anchors
            or 'https://' not in body.split('{#refs}')[-1] or 'map' in article.anchors):
        raise ValueError(f'{slug} 检查章节锚点与参考资料')
    if not diagrams.FENCE.search(body) or re.search(r'\{\{[<%]', body.replace('{{< map >}}', '')):
        raise ValueError(f'{slug} 检查图表与短代码')
    if 'book:' in CROSS_LINK.sub('', body):
        raise ValueError(f'{slug} 站内引用格式错误')
    if 'revision' in meta and (not isinstance(meta['revision'], str) or not meta['revision'].strip()):
        raise ValueError(f'{slug} 缺少修订说明')
    if any(not re.fullmatch(ASSET, name) or f']({name})' not in body
           for name in files if name != 'index.md'):
        raise ValueError(f'{slug} 只接收随文使用的本地图片')
    for src in re.findall(r'!\[.*?\]\(([^)]*)\)', body, re.DOTALL):
        if src not in files or not ASSET.fullmatch(src):
            raise ValueError(f'{slug} 缺少图片 {src}')
    return article


def read_files(folder):
    files = {}
    for path in folder.iterdir():
        if path.name == '.DS_Store':
            continue
        if path.is_symlink() or not path.is_file():
            raise ValueError(f'不支持的附件 {path}')
        files[path.name] = path.read_bytes()
    return files


def approved(files, review):
    return (isinstance(review, dict) and review.get('status') == 'approved'
            and review.get('sha256') == digest(files)
            and all(isinstance(review.get(k), str) and review[k].strip()
                    for k in ('evidence', 'reviewer')))


def inventory(root=ROOT):
    books = []
    for folder in sorted((root / 'manuscripts').iterdir()):
        review = root / 'reviews' / f'{folder.name}.json'
        if folder.is_symlink() or not folder.is_dir() or not review.is_file():
            continue
        files = read_files(folder)
        if approved(files, json.loads(review.read_text())):
            books.append(parse(folder.name, files))
    books.sort(key=lambda b: b.meta['order'])
    for keys in [('order',), ('topic', 'season', 'chapter')]:
        if len({tuple(b.meta[k] for k in keys) for b in books}) != len(books):
            raise ValueError(f'重复的篇序 {keys}')
    return books


def previous_book(slug, version=None):
    """Recover an exact deployed version, or the last approval for a draft's slot."""
    def git(*args):
        return subprocess.check_output(['git', *args], cwd=ROOT)

    directory = f'manuscripts/{slug}'
    receipt = f'reviews/{slug}.json'
    for commit in git('log', '--format=%H', '--', receipt).decode().splitlines():
        if not git('ls-tree', commit, '--', receipt):
            continue
        review = json.loads(git('show', f'{commit}:{receipt}'))
        if not isinstance(review, dict) or review.get('status') != 'approved':
            continue
        if version is not None and review.get('sha256') != version:
            continue
        names = git('ls-tree', '--name-only', f'{commit}:{directory}').decode().splitlines()
        files = {name: git('show', f'{commit}:{directory}/{name}') for name in names}
        if approved(files, review):
            return parse(slug, files)
    if version is not None:
        raise ValueError(f'找不到上次核准的版本 {slug}，请核对完整 Git 历史')


def validate_manifest(rows, day):
    if not isinstance(rows, list) or not rows:
        raise ValueError('缺少上一次的有效发布清单')
    seen = set()
    last = dt.date.min
    for entry in rows:
        if (not isinstance(entry, dict) or set(entry) != {'id', 'date', 'version'}
                or not all(isinstance(v, str) for v in entry.values())):
            raise ValueError('发布清单字段不完整')
        slug = entry['id']
        when = dt.date.fromisoformat(entry['date'])
        if (not re.fullmatch(SLUG, slug) or slug in seen or not last < when <= day
                or when.isoformat() != entry['date']
                or not re.fullmatch('[0-9a-f]{64}', entry['version'])):
            raise ValueError(f'无效的发布记录 {slug}')
        seen.add(slug)
        last = when
    return rows


def record(book, day):
    return {'id': book.slug, 'date': day.isoformat(), 'version': book.version}


def select(books, previous, day):
    if previous and previous[-1]['date'] == day.isoformat():
        return previous
    used = {row['id'] for row in previous}
    sunday = day.weekday() == 6
    if not used and sunday:
        return []
    published = {(b.meta['topic'], b.meta['season'], b.meta['chapter'])
                 for b in books if b.slug in used}
    for b in sorted(books, key=lambda b: b.meta['order']):
        topic, season, chapter = (b.meta[k] for k in ('topic', 'season', 'chapter'))
        if b.slug in used or (topic == 'roam') != sunday:
            continue
        if not used and b.slug != 'network':
            continue
        if chapter > 1 and (topic, season, chapter - 1) not in published:
            continue
        if season > 1 and chapter == 1:
            finale = SEASON_ENDS.get((topic, season - 1))
            if finale is not None and (topic, season - 1, finale) not in published:
                continue
        return [*previous, record(b, day)]
    return previous


def visible(books, previous, day, preview):
    by_id = {b.slug: b for b in books}
    if preview:
        # Preview dates are illustrative. Put the first two Sundays on the two roaming pieces.
        start = day - dt.timedelta(days=max(0, len(books) - 1))
        start -= dt.timedelta(days=start.weekday())
        return [(b, record(b, start + dt.timedelta(days=i))) for i, b in enumerate(books)]
    same_day = bool(previous and previous[-1]['date'] == day.isoformat())
    rows = []
    for row in previous:
        slug = row['id']
        book = by_id.get(slug)
        if not book or book.version != row['version']:
            old = previous_book(slug, row['version'])
            if book and not same_day:
                if not book.meta.get('revision') or old.anchors.keys() - book.anchors.keys():
                    raise ValueError(f'{slug} 订正须保留锚点和说明')
                if any(old.meta[k] != book.meta[k] for k in ('topic', 'season', 'chapter')):
                    raise ValueError(f'{slug} 已发布的篇序不可变更')
                row = dict(row, version=book.version)
            else:
                by_id[slug] = old
        rows.append(row)
    rows = select(by_id.values(), rows, day)
    return [(by_id[r['id']], r) for r in rows]


def weekly_issues(day, root=ROOT, *, online=False):
    archive = weekly.published() if online else {}
    # The skill also saves unselected reports in ai-curiosity/.
    catalog = json.loads((root / 'data/weekly.json').read_text())
    for stamp, info in catalog.items():
        if weekly.issue_date(stamp) <= day:
            archive[stamp] = weekly.local_issue(root, stamp, info)
    if online:
        weekly.merge(archive, weekly.dispatch_input(), day)
    for stamp, info in archive.items():
        if weekly.issue_date(stamp) > day:
            raise ValueError(f'线上周刊日期晚于构建日 {stamp}')
        weekly.validate_issue(stamp, info)
    return archive


def home_details(body):
    # Prefer the explanatory graphic over a personal photo or a generated flowchart.
    image = re.search(r'^!\[(.+?)\]\(([a-z0-9-]+\.(?:png|webp))\)', body, re.M)
    if not image:
        image = re.search(r'^!\[(.+?)\]\(([a-f0-9]+\.svg)\)', body, re.M)
    cover = None
    if image:
        headings = HEADING.findall(body, 0, image.start())
        cover = dict(file=image[2], alt=image[1], section=headings[-1][1] if headings else '')

    refs = body.partition('{#refs}')[2]
    sources = []
    for title, url in re.findall(r'(?<!!)\[([^\]\n]+)\]\((https://(?:[^\s()]|\([^\s()]*\))+)\)', refs):
        if url.startswith(('https://biyego.com/', 'https://blog.biyego.com/')):
            continue
        sources.append(dict(title=title, url=url))
        if len(sources) == 2:
            break
    return dict(cover=cover, sources=sources)


def stage(content, entries, issues):
    active = {book.slug: book for book, row in entries}
    sources = {src for b in active.values() for src in diagrams.FENCE.findall(b.body)}
    vertical = {s: diagrams.compact(s) for s in sources if s.startswith('flowchart ')}
    pictures = diagrams.render(sources.union(vertical.values()), BUILD / 'diagrams')
    topics = json.loads((ROOT / 'data/topics.json').read_text())

    def write(path, meta, body=''):
        dest = content / path
        dest.parent.mkdir(exist_ok=True, parents=True)
        dest.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + '\n\n' + body)

    def resolve(match):
        label, slug, anchor = match.groups()
        if slug not in active:
            return label
        if anchor and anchor not in active[slug].anchors:
            raise ValueError(f'小节不存在 {slug}#{anchor}')
        suffix = '#' + anchor if anchor else ''
        return f'[{label}](/read/{slug}/{suffix})'

    write('read/_index.md', {'title': '全部文章'})
    write('topics/_index.md', {'title': '全部专题'})
    write('ideas.md', {'title': '好奇心清单', 'layout': 'ideas'})
    for stamp, issue in issues.items():
        body = issue['body']
        landmarks = []
        for heading, anchor in weekly.SECTIONS.items():
            title = heading.replace('候选素材', '本周清单')
            body = re.sub(f'^## {heading}[ \t]*$', f'## {title} {{#{anchor}}}', body, flags=re.M)
            landmarks.append({'id': anchor, 'title': title.split('、', 1)[1]})
        fields = dict(title=issue['title'], summary=issue['summary'], date=stamp,
                      key=stamp, landmarks=landmarks)
        write(f'weekly/{stamp}.md', fields, body)
    if issues:
        write('weekly/_index.md', {'title': 'AI 好奇周刊'})
    for key in TOPICS:
        if any(b.meta['topic'] == key for b in active.values()):
            write(f'topics/{key}/_index.md', {'title': topics[key]['title'], 'topic': key})
    for b, row in entries:
        folder = content / 'read' / b.slug
        folder.mkdir(parents=True)
        for name, data in b.files.items():
            if name != 'index.md':
                (folder / name).write_bytes(data)

        def diagram(match):
            path = pictures[match[1]]
            shutil.copyfile(path, folder / path.name)
            if match[1] in vertical:
                shutil.copyfile(pictures[vertical[match[1]]], folder / (path.stem + '-mobile.svg'))
            labels = re.findall(r'\["([^"\n]+)"\]', match[1])
            alt = '、'.join(labels) or '示意图，说明见下文'
            return f'![{alt}]({path.name})'

        body = diagrams.FENCE.sub(diagram, CROSS_LINK.sub(resolve, b.body))
        links = [{'id': key, 'why': reason} for key, reason in b.meta['related'].items()
                 if key in active]
        minutes = math.ceil(len(re.findall(r'[\u3400-\u9fff]', b.body)) / 180)
        fields = {k: b.meta[k] for k in ('title', 'summary', 'topic', 'chapter', 'season', 'part')}
        fields.update(date=row['date'], key=b.slug, minutes=max(10, minutes), links=links,
                      revision=b.meta.get('revision', ''), hasmap='{{< map >}}' in b.body,
                      landmarks=[{'id': k, 'title': v} for k, v in b.anchors.items()])
        fields.update(home_details(body))
        write(f'read/{b.slug}/index.md', fields, body)


def build(entries, mode, base, day, *, online_weekly=False):
    if not entries:
        raise ValueError('当前没有可供展示的核准稿')
    output = BUILD / mode
    if output.exists() and not output.is_symlink():
        raise ValueError(f'输出路径已被占用 {output}')
    old = output.resolve() if output.is_symlink() else None
    work = Path(tempfile.mkdtemp(prefix=mode + '-', dir=BUILD))
    dest = work / 'site'
    try:
        issues = weekly_issues(day, online=online_weekly)
        stage(work / 'content', entries, issues)
        hugo = Path(sys.executable).with_name('hugo')
        subprocess.run([str(hugo) if hugo.exists() else 'hugo', '--contentDir', str(work / 'content'),
                        '--destination', str(dest), '--baseURL', base, '--buildFuture'],
                       cwd=ROOT, check=True)
        if mode == 'release':
            (dest / 'releases.json').write_text(json.dumps([row for _, row in entries], indent=2) + '\n')
        if issues:
            (dest / 'weekly.json').write_text(json.dumps(issues, ensure_ascii=False) + '\n')
        check.check(dest)
        tmp = work / 'next'
        tmp.symlink_to(dest)
        tmp.replace(output)
    except BaseException:
        shutil.rmtree(work)
        raise
    if old and old.parent.parent == BUILD and old.parent.name.startswith(mode + '-'):
        shutil.rmtree(old.parent, ignore_errors=True)
    print(f'{len(entries)} 篇 · {output}')


def main():
    parser = argparse.ArgumentParser()
    modes = parser.add_subparsers(dest='mode', required=True)
    view = modes.add_parser('preview')
    view.add_argument('--base', default='http://127.0.0.1:1313/')
    release = modes.add_parser('release')
    release.add_argument('--base', default='https://ai.biyego.com/')
    release.add_argument('--day', type=dt.date.fromisoformat, default=today())
    release.add_argument('--online-weekly', action='store_true', help='从 Pages 恢复周刊并接收本次投稿')
    source = release.add_mutually_exclusive_group(required=True)
    source.add_argument('--first', action='store_true')
    source.add_argument('--previous', type=Path)
    args = parser.parse_args()
    BUILD.mkdir(exist_ok=True)
    with (BUILD / 'build.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        preview = args.mode == 'preview'
        day = today() if preview else args.day
        previous = []
        if not preview and args.previous:
            previous = validate_manifest(json.loads(args.previous.read_text()), day)
        build(visible(inventory(), previous, day, preview), args.mode, args.base, day,
              online_weekly=not preview and args.online_weekly)


if __name__ == '__main__':
    main()
