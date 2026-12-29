"""Fail the build on broken local links, anchors, or publication-set drift."""

from html.parser import HTMLParser
import json
from pathlib import Path
import sys
from urllib.parse import urljoin, urlsplit, unquote
from xml.etree import ElementTree


class Links(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.ids = set()
        self.urls = []
        self.feed(path.read_text())

    def handle_starttag(self, tag, attrs):
        fields = dict(attrs)
        if 'id' in fields:
            self.ids.add(fields['id'])
        for key in ['href', 'src', 'srcset']:
            if key in fields:
                self.urls.append(fields[key])


def check(folder):
    pages = {'/' + p.relative_to(folder).as_posix().removesuffix('index.html'): Links(p)
             for p in folder.rglob('*.html')}
    for name, page in pages.items():
        for url in page.urls:
            parsed = urlsplit(urljoin(name, url))
            if parsed.scheme == 'https' or parsed.hostname in ('127.0.0.1', 'localhost'):
                continue
            path = unquote(parsed.path)
            if parsed.scheme or parsed.netloc or '..' in path.split('/'):
                raise ValueError(f'{name} 无效链接 {url}')
            if path not in pages and not (folder / path.lstrip('/')).is_file():
                raise ValueError(f'{name} 缺少文件 {url}')
            if parsed.fragment and unquote(parsed.fragment) not in pages[path].ids:
                raise ValueError(f'{name} 锚点失效 {url}')
    daily = {p for p in pages if p.startswith('/read/') and p != '/read/'}
    weekly = {p for p in pages if p.startswith('/weekly/') and p != '/weekly/'}
    published = daily | weekly
    index = {x['url'] for x in json.loads((folder / 'index.json').read_text())}
    feed = {urlsplit(x.text).path for x in ElementTree.parse(folder / 'index.xml').findall('.//item/link')}
    sitemap = {urlsplit(x.text).path for x in ElementTree.parse(folder / 'sitemap.xml').findall('.//{*}loc')}
    if not daily or published != index or published != feed or set(pages) - sitemap - {'/404.html'}:
        raise ValueError(f'页面、搜索、RSS 或站点地图不一致 {published ^ index} {published ^ feed} {set(pages) - sitemap}')
    manifest = folder / 'releases.json'
    archive = folder / 'weekly.json'
    if weekly or archive.exists():
        dates = json.loads(archive.read_text())
        if weekly != {f'/weekly/{stamp}/' for stamp in dates}:
            raise ValueError('周刊归档和实际页面不一致')
    if manifest.exists():
        expected = {'/read/' + x['id'] + '/' for x in json.loads(manifest.read_text())}
        if daily != expected:
            raise ValueError('发布清单和实际页面不一致')
    print(f'检查通过，{len(pages)} 页、{len(daily)} 篇、{len(weekly)} 期周刊、站内链接、搜索、RSS 和站点地图')


if __name__ == '__main__':
    check(Path(sys.argv[1]))
