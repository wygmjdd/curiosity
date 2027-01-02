# 好奇心图书馆

从一个问题开始，系统地理解一个领域。

[实施与验收计划](docs/superpowers/plans/2026-12-27-curiosity-v1.md) · [首版设计](docs/superpowers/specs/2026-12-27-curiosity-library-design.md) · [第一季大纲](editorial/season.md) · [写作与复核](editorial/prompt.md) · [平叙写作规范](.agents/skills/curiosity-plain-zh/SKILL.md) · [案例出处](editorial/sources.md)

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

打开 [首页](http://127.0.0.1:1313/)。预览按篇序展示全部核准稿，日期统一用预览当天。图片和脚本随页面提供。更新内容、模板或样式后重跑第一条命令，刷新即可。预览目录指向最后一次检查通过的静态文件。

这次验收由当前 Mac 登录会话中的临时服务 `com.biyego.curiosity.preview` 提供，运行时可直接打开链接。用 `launchctl remove com.biyego.curiosity.preview` 停止。下次登录后可按上面的命令启动。

1. 从[神经网络总览](http://127.0.0.1:1313/read/network/)点开知识地图，在放大图上选“激活函数”，可以直接读到 [ReLU 小节](http://127.0.0.1:1313/read/hidden/#relu)。
2. 打开[称一份重庆小面](http://127.0.0.1:1313/read/descent/#math)，点文章上方的“知识地图”，再回首页。参考资料下方会出现“继续阅读”。向下滚动进入新小节会更新位置，回翻查图会保留进度，点本文目录可以重新定位。
3. 试读[人类的记忆](http://127.0.0.1:1313/read/recall/)与[好奇心漫游](http://127.0.0.1:1313/topics/roam/)。按 `/` 搜索“菌席”能查到正文。导航中的[清单](data/ideas.json)可直接编辑。
4. 打开 [Agent 开发](http://127.0.0.1:1313/topics/agent/)，从[知识地图](http://127.0.0.1:1313/read/agents/#map)进入 Harness、MCP 或多 Agent 协作。用 Python 可以离线跑通[本地 MCP 通信练习](http://127.0.0.1:1313/read/mcp-stdio/#run)。
5. 打开[灵魂与意识](http://127.0.0.1:1313/topics/consciousness/)，按标题里的【科学】或【故事】选读，或从[知识地图](http://127.0.0.1:1313/read/consciousness/#map)跳到感兴趣的问题。

书签只在当前浏览器和站点地址下保存，键为 `curiosity:last-section`，内容是文章和小节标识。清除网站数据会清掉书签。站内没有登录。预计阅读时间按每分钟约 180 个汉字估算，读图和练习至少留 10 分钟。

## AI 好奇周刊

手工采集和周日任务都使用仓库里的[周刊采集技能](.agents/skills/ai-curiosity-radar/SKILL.md)和[平叙写作规范](.agents/skills/curiosity-plain-zh/SKILL.md)，无需另装同名技能。动笔前读两份文件，交稿前按平叙规范逐段、逐行复核标题、摘要、四个模块和素材表。补跑复用已有稿件时也要复核。

本机 Orca 任务「AI 好奇周刊 · 周日采集与发布」每周日 20:00（上海时间）在这个工作区开启新会话。需要 Mac 上的 Orca 调度服务、已登录的 Codex 和联网能力。错过时间后可在 12 小时内补跑一次，仍取本期周一至周日，记录实际采集时刻。手工采集时可以在仓库根目录发起以下请求。

```text
请先读仓库里的 .agents/skills/ai-curiosity-radar/SKILL.md 和 .agents/skills/curiosity-plain-zh/SKILL.md。整理最近 7 天的 AI 好奇周刊，按采集技能去重、核验并保留四个模块和六列素材表。按平叙规范写作并复核，正文保存到 ai-curiosity/YYYY-MM-DD.md，另给本期拟一个问题式标题和一句摘要。
```

核对内容后，在 [周刊目录](data/weekly.json) 以窗口截止日为键填写 `title` 和 `summary`。正文沿用技能的 Markdown，网页把「候选素材」排成可展开的「本周清单」。

首次接入时将栏目、存档和工作流部署到默认分支，并用 `gh auth login --hostname github.com --git-protocol ssh --skip-ssh-key --web` 登录有该仓库 Actions 运行权限的账号。

周日任务先运行 `.venv/bin/python scripts/library.py preview`，检查[本地周刊](http://127.0.0.1:1313/weekly/)的目录、来源和正文，再用下列命令把同一份已检查稿件交给 [Pages 流程](.github/workflows/pages.yml)。手工补跑时把日期换成本期周日。

```sh
.venv/bin/python scripts/weekly.py YYYY-MM-DD
```

命令通过 `workflow_dispatch` 提交这一期的标题、摘要和 Markdown，后续每期无需推送 Git。通过返回的运行链接查看进度，核对线上 `/weekly/YYYY-MM-DD/`、目录、搜索和 RSS 后确认发布。缺少权限或构建失败时保留本地稿件，修复后可用同一日期重试。同日同稿合并为一期，同日不同稿会报错。

线上重建时，`--online-weekly` 从上次成功部署的 `/weekly.json` 读回已发布周刊，并核对线上搜索索引。仓库里已到期的周刊作为历史存档与人工订正来源。`releases.json` 只记录专题文章。周刊按截止日倒序排列，与专题文章共用搜索、RSS 和站点地图。

## 稿件、备稿与订正

文章放在 `manuscripts/<id>/index.md`，以 [network](manuscripts/network/index.md) 和 [descent](manuscripts/descent/index.md) 为例。目录名决定固定链接。开头用 TOML 列出标题、摘要、专题、季、篇序、分组、候选顺序和推荐理由。二级标题带固定英文锚点，正文用 `[概念](book:hidden#relu)`。相关目标可见时自动出现链接、推荐和地图节点。地图数据在 [topics.json](data/topics.json)，总览中插入 `{{< map >}}`。图片放在同目录，用相对文件名引用。流程图写成 Mermaid 代码块，下一段解释图意。横向图会另排手机竖版，图注宜用节点名称指路。

[本地备稿操作](ops/editor.md) 说明如何让 Codex 或 Cursor 按同一份专业科普指引写稿、去 AI 味，另开会话核查，并用 macOS 定时任务分批补稿。库存低于 15 篇时启动补稿，分批补到 30 篇。计划发布前可这样只看库存。

```sh
.venv/bin/python scripts/editor.py --first --dry-run
```

审核记录在 `reviews/<id>.json`。纯文本稿按 Markdown 原始字节计算 SHA-256，有附件时对排序的“文件名到文件散列”JSON 再求摘要。改正文、资料、随文图或图表后，复核通过前的版本自动退出备稿。订正已发布文章请沿用目录名、原小节锚点、专题与篇序，并在扉页写 `revision` 说明。核准稿、附件、复核记录应一起提交。

每次构建都发布通过复核和校验的订正稿，包括同日修订。文章保留原链接和首发日期。新版尚未通过复核时，构建会依据上次成功发布的清单，从 Git 历史中恢复原稿和附件。

## 演练批量发布

```sh
.venv/bin/python -m unittest discover -s tests
.venv/bin/python scripts/library.py release --first
.venv/bin/python scripts/library.py release --previous .build/release/releases.json
.venv/bin/python scripts/check.py .build/release
```

`--first` 从空清单启动，以后用 `--previous` 指定最近一次成功发布的清单。每次构建发布所有前置篇目齐全的核准稿。同批可以连续发布多章，缺章只影响依赖它的后续篇目。旧文保留首发日期，新稿按上海当天记入清单，演练时可用 `--day` 指定日期。同日可以追加新稿，重复构建不会重复发布。

每次推送到 `main` 都会自动触发 [Pages 部署](.github/workflows/pages.yml)，也可以手动运行或由周日的周刊任务触发。清单错误、引用断裂、图渲染失败等会终止构建。搜索、RSS、站点地图和图片均取自同一批可见文章。

投入使用前要配置 GitHub Pages 和 `ai.biyego.com`。首次手工运行勾选 `first`，仅在清单返回 404 时从头开始。此后优先读取线上 `/releases.json`，只上传 `.build/release` 的内容。暂缓公开的稿件请留在本地，公开仓库中的源码可直接阅读。
