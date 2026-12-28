"""Render the theme's pinned Mermaid offline. Only the resulting images ship."""

import hashlib
import re
import subprocess
from tempfile import NamedTemporaryFile
import xml.etree.ElementTree as ET
from pathlib import Path

from playwright.sync_api import sync_playwright


FENCE = re.compile(r'^```mermaid[ \t]*\n(.*?)\n```[ \t]*$', re.MULTILINE | re.DOTALL)
INIT = """() => mermaid.initialize({
    startOnLoad: false, securityLevel: 'strict', theme: 'base',
    fontFamily: 'system-ui, sans-serif', htmlLabels: false,
    flowchart: {htmlLabels: false, useMaxWidth: false, curve: 'basis', padding: 14},
    themeVariables: {
        primaryColor: '#eff5fc', primaryBorderColor: '#6183a9', primaryTextColor: '#132d48',
        lineColor: '#577493', edgeLabelBackground: '#fff', fontSize: '16px'
    }
})"""


def compact(source):
    """Wrap long Chinese labels in the mobile copy without splitting math or numbers."""
    def wrap(match):
        label = match[1]
        parts = re.split('(?<=，)', label)
        lines = []
        for part in parts:
            if not part:
                continue
            count = (len(part) + 5) // 6
            size = (len(part) + count - 1) // count
            lines.extend(part[i:i + size] for i in range(0, len(part), size))
        return '["' + '<br/>'.join(lines) + '"]'

    if not source.startswith('flowchart '):
        return source
    config = '---\nconfig:\n  flowchart:\n    padding: 7\n    nodeSpacing: 14\n    rankSpacing: 36\n---\n'
    vertical = source.replace('flowchart LR', 'flowchart TD', 1)
    return config + re.sub(r'\["([\u3400-\u9fff，？、]{7,})"\]', wrap, vertical)


def render(sources, cache):
    if not sources:
        return {}
    cache.mkdir(parents=True, exist_ok=True)
    module = subprocess.check_output(['go', 'list', '-m', '-f', '{{.Dir}}',
                                      'github.com/alex-shpak/hugo-book'], text=True).strip()
    script = Path(module) / 'static/mermaid.min.js'
    renderer = hashlib.sha256(script.read_bytes() + INIT.encode()).hexdigest()
    paths = {s: cache / (hashlib.sha256((renderer + s).encode()).hexdigest() + '.svg')
             for s in sources}
    pending = [(s, file) for s, file in paths.items() if not file.exists()]
    if pending:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(offline=True)
            page.add_script_tag(path=script)
            page.evaluate(INIT)
            for source, path in pending:
                svg = page.evaluate("async s => (await mermaid.render('diagram', s)).svg", source)
                root = ET.fromstring(svg)
                if 'viewBox' not in root.attrib or not root.findall('.//{*}text'):
                    raise ValueError('图中缺少文字或尺寸')
                with NamedTemporaryFile('w', dir=cache, delete=False) as tmp:
                    tmp.write(svg)
                Path(tmp.name).replace(path)
            browser.close()
    return paths
