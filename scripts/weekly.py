"""Pass one verified Sunday issue to Pages and keep it across future daily builds."""

import argparse
import datetime as dt
import json
import os
from pathlib import Path
import re
import subprocess
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo


SECTIONS = {
    '一、先看这几件事': 'highlights',
    '二、候选素材': 'digest',
    '三、深读与实践建议': 'practice',
    '四、覆盖与缺口': 'coverage',
}


def dispatch_input():
    if os.environ.get('GITHUB_EVENT_NAME') != 'workflow_dispatch':
        return ''
    event = json.loads(Path(os.environ['GITHUB_EVENT_PATH']).read_text())
    return event.get('inputs', {}).get('weekly', '')


def read_site(name):
    run = f'{os.environ["GITHUB_RUN_ID"]}-{os.environ["GITHUB_RUN_ATTEMPT"]}'
    url = f'https://ai.biyego.com/{name}?run={run}'
    with urlopen(Request(url, headers={'Cache-Control': 'no-cache'}), timeout=25) as response:
        return json.load(response)


def published():
    index = read_site('index.json')
    if not isinstance(index, list) or not index:
        raise ValueError('线上索引无效')
    pages = {row['url'] for row in index if row['url'].startswith('/weekly/')}
    try:
        archive = read_site('weekly.json')
    except HTTPError as error:
        # The deployment before the first issue has no archive yet.
        if error.code != 404 or pages:
            raise
        error.close()
        return {}
    if not isinstance(archive, dict) or pages != {f'/weekly/{stamp}/' for stamp in archive}:
        raise ValueError('线上周刊归档与索引不一致')
    return archive


def issue_date(stamp):
    day = dt.date.fromisoformat(stamp)
    if stamp != day.isoformat():
        raise ValueError(f'无效周刊日期 {stamp}')
    return day


def local_issue(root, stamp, info):
    path = root / 'ai-curiosity' / f'{stamp}.md'
    if path.is_symlink() or not path.is_file():
        raise ValueError(f'缺少周刊原稿 {stamp}')
    if not isinstance(info, dict) or not {'title', 'summary'} <= info.keys():
        raise ValueError(f'检查周刊标题和摘要 {stamp}')
    return dict(title=info['title'], summary=info['summary'], body=path.read_text())


def validate_issue(stamp, issue):
    if (not isinstance(issue, dict) or set(issue) != {'title', 'summary', 'body'}
            or not all(isinstance(v, str) and v.strip() for v in issue.values())):
        raise ValueError(f'检查周刊标题、摘要和正文 {stamp}')
    body = issue['body']
    parts = re.split(r'^## (.+?)[ \t]*$', body, flags=re.M)
    if (parts[1::2] != list(SECTIONS) or re.search(r'\{\{[<%]', body)
            or '](https://' not in body):
        raise ValueError(f'检查周刊四个模块、短代码与来源 {stamp}')
    return parts[::2]


def validate_submission(stamp, issue, today):
    day = issue_date(stamp)
    if day.weekday() != 6 or day > today:
        raise ValueError(f'自动发布仅接受已经到期的周日稿 {stamp}')
    intro, highlights, table, practice, coverage = validate_issue(stamp, issue)
    if (not intro.strip() or not coverage.strip()
            or any('](https://' not in section for section in (highlights, practice))):
        raise ValueError('检查周刊采集时间、要点与实践来源、覆盖情况')
    headers = '类别 项目或事件 具体变化 实践方向 日期／状态 来源'.split()
    rows = [[cell.strip() for cell in line.strip().strip('|').split('|')]
            for line in table.splitlines() if line.lstrip().startswith('|')]
    if (len(rows) < 3 or rows[0] != headers or len(rows[1]) != 6
            or not all(re.fullmatch(':?-{3,}:?', cell) for cell in rows[1])):
        raise ValueError('缺少周刊六列素材表')
    for row in rows[2:]:
        if len(row) != 6 or not all(row) or not re.search(r'\]\(https://[^\s)]+\)', row[-1]):
            raise ValueError('周刊条目不完整或缺少 HTTPS 原文')


def merge(archive, incoming, day):
    if not incoming:
        return
    data = json.loads(incoming)
    if not isinstance(data, dict) or len(data) != 1:
        raise ValueError('每次只接收一期周刊')
    stamp, issue = next(iter(data.items()))
    if stamp in archive and issue != archive[stamp]:
        raise ValueError(f'已发布的 {stamp} 与提交的周刊不同')
    validate_submission(stamp, issue, day)
    archive[stamp] = issue


def submit(stamp):
    root = Path(__file__).resolve().parents[1]
    issue_date(stamp)
    catalog = json.loads((root / 'data/weekly.json').read_text())
    issue = local_issue(root, stamp, catalog[stamp])
    validate_submission(stamp, issue, dt.datetime.now(ZoneInfo('Asia/Shanghai')).date())
    preview = root / '.build/preview/weekly.json'
    if not preview.is_file() or json.loads(preview.read_text()).get(stamp) != issue:
        raise ValueError('本期尚未通过预览检查或内容已修改，请先运行 scripts/library.py preview')
    payload = json.dumps({stamp: issue}, ensure_ascii=False)
    subprocess.run(['gh', 'workflow', 'run', 'pages.yml', '-R', 'github.com/wygmjdd/curiosity',
                    '--ref', 'main', '--json'], input=json.dumps({'weekly': payload}, ensure_ascii=False),
                   text=True, check=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='只将指定日期的周刊交给 GitHub Pages')
    parser.add_argument('stamp', help='周日日期 YYYY-MM-DD')
    submit(parser.parse_args().stamp)
