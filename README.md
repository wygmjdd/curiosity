# 好奇心图书馆

每一份好奇心，都可以长成一本书。

[实施与验收计划](docs/superpowers/plans/2026-12-27-curiosity-v1.md) · [首版设计](docs/superpowers/specs/2026-12-27-curiosity-library-design.md) · [第一季大纲](editorial/season.md) · [写作与复核](editorial/prompt.md) · [案例出处](editorial/sources.md)

## 在本机试读

从仓库根目录执行。已装好环境时，直接从构建预览开始。Python 3.11 以上、Go 1.25 以上，Hugo Extended 及 Playwright 的版本见 requirements.txt。

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
go mod download
.venv/bin/python -m playwright install chromium
```

```sh
.venv/bin/python scripts/library.py preview
.venv/bin/python -m http.server 1313 --bind 127.0.0.1 --directory .build/preview
```

打开 [首页](http://127.0.0.1:1313/)。预览按候选顺序展示全部核准稿，日期从一个周一开始模拟。图片和脚本随页面提供。更新内容、模板或样式后重跑第一条命令，刷新即可。预览目录指向最后一次检查通过的静态文件。

这次验收由当前 Mac 登录会话中的临时服务 `com.biyego.curiosity.preview` 提供，运行时可直接打开链接。用 `launchctl remove com.biyego.curiosity.preview` 停止。下次登录后可按上面的命令启动。

1. 从[神经网络总览](http://127.0.0.1:1313/read/network/)点开知识地图，在放大图上选“激活函数”，可以直接读到 [ReLU 小节](http://127.0.0.1:1313/read/hidden/#relu)。
2. 打开[称一份重庆小面](http://127.0.0.1:1313/read/descent/#math)，点文章上方的“知识地图”，再回首页。照片下面会出现“继续阅读”。向下滚动进入新小节会更新位置，回翻查图会保留进度，点本文目录可以重新定位。
3. 试读[人类的记忆](http://127.0.0.1:1313/read/recall/)与[好奇心漫游](http://127.0.0.1:1313/topics/roam/)。按 `/` 搜索“菌席”能查到正文。导航中的[清单](data/ideas.json)可直接编辑。

书签只在当前浏览器和站点地址下保存，键为 `curiosity:last-section`，内容是文章和小节标识。清除网站数据会清掉书签。站内没有登录。预计阅读时间按每分钟约 180 个汉字估算，读图和练习至少留 10 分钟。

## 稿件、备稿与订正

文章放在 `manuscripts/<id>/index.md`，以 [network](manuscripts/network/index.md) 和 [descent](manuscripts/descent/index.md) 为例。目录名决定固定链接。开头用 TOML 列出标题、摘要、专题、季、篇序、分组、候选顺序和推荐理由。二级标题带固定英文锚点，正文用 `[概念](book:hidden#relu)`。相关目标可见时自动出现链接、推荐和地图节点。地图数据在 [topics.json](data/topics.json)，总览中插入 `{{< map >}}`。图片放在同目录，用相对文件名引用。流程图写成 Mermaid 代码块，下一段解释图意。横向图会另排手机竖版，图注宜用节点名称指路。

[本地备稿操作](ops/editor.md) 说明如何让 Codex 或 Cursor 按同一份专业科普指引写稿、去 AI 味，另开会话核查，并用 macOS 定时任务分批补稿。库存低于 15 篇时启动补稿，分批补到 30 篇。计划发布前可这样只看库存。

```sh
.venv/bin/python scripts/editor.py --first --dry-run
```

审核记录在 `reviews/<id>.json`。纯文本稿按 Markdown 原始字节计算 SHA-256，有附件时对排序的“文件名到文件散列”JSON 再求摘要。改正文、资料、随文图或图表后，复核通过前的版本自动退出备稿。订正已发布文章请沿用目录名、原小节锚点、专题与篇序，并在扉页写 `revision` 说明。旧版本从成功发布清单和完整 Git 历史中恢复。核准稿、附件、复核记录应一起提交。同日重跑锁定已发版本，下一个发布日可以展示订正。

## 演练按日发布

```sh
.venv/bin/python -m unittest discover -s tests
.venv/bin/python scripts/library.py release --first --day 2026-12-14
.venv/bin/python scripts/library.py release --previous .build/release/releases.json --day 2026-12-15
.venv/bin/python scripts/check.py .build/release
```

`--first` 从空清单启动，选第一个主线日。以后用 `--previous` 指定最近一次成功发布的清单。省略 `--day` 时按上海当天计算。周日只选漫游，其他日子按前置篇序选最早的可用稿。缺稿时沿用旧站，错过的稿件排到下一个合适的日子。清单错误、引用断裂、图渲染失败等会终止构建。搜索、RSS、站点地图和图片均取自同一批可见文章。

[Pages 流程](.github/workflows/pages.yml) 约在上海时间每天 06:17 由默认分支调度，也能手动重试。投入使用前要配置 GitHub Pages 和 `ai.biyego.com`。首次手工运行勾选 `first`，仅在清单返回 404 时从头开始。此后优先读取线上 `/releases.json`，只上传 `.build/release` 的内容。公开仓库的源码中可以提前阅读备稿。Mac 上新增的内容进入远端默认分支后才参与线上排期。
