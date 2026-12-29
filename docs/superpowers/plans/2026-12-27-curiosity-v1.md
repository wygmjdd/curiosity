# 好奇心图书馆 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 交付本地可验收的双栏静态站、十五篇首批稿件、写作规范及单日发布流程。

**Architecture:** Markdown 作为可审阅稿源，Python 校验版本、选择可见文章、预渲染图，Hugo Book 构建页面。Mac 上的创作与 GitHub 上的日更使用相同的稿件标识和复核结果。

**Tech Stack:** Hugo Extended、Hugo Book v0.14.0、Python 3.11+、Playwright、Mermaid、浏览器原生 JS、GitHub Actions、launchd。

**Spec:** [首版设计稿](../specs/2026-12-27-curiosity-library-design.md)

## Global Constraints

- 从一个问题开始，系统地理解一个领域。延续双栏原型，正文最大宽度约 864 像素。
- 文章标注“AI 撰写”。新稿和修订稿使用专业科普口吻，润色只做去 AI 味。每篇约 10～20 分钟。独立核查和版本绑定后入库。
- 上海自然日，全站每天最多一篇。周日只发好奇心漫游，储备 15～30 篇。离线验收可看全部合格稿。
- 在 curiosity 本地分支完成，首发日待定。只在本地演练部署及定时调度，个人主页、原博客迁移和全局网络另行安排。

## Review Focus

1. 同一天重跑，周六失败后周日恢复，保留首个选定版本和每日上限。
2. 新稿未审核或已发稿正在修订，旧网站内容仍然可用，草稿与附件不出现在发布目录。
3. 旧锚点、受限存储、读到中途返回地图，保留阅读入口，避免错误覆盖。
4. 深色和 320 像素宽度，地图、公式和图仍可读，放大后可操作。
5. 多个生成进程、输出中断、核查失败及库存临界值，保留可恢复稿件和复核证据。

---

### Task 1: 首批稿件与写作规范

**Files**　`manuscripts/<id>/index.md`、`editorial/prompt.md`、`editorial/season.md`、`editorial/sources.md`。

**Interfaces**　首行 `+++` 的 TOML 扉页包含 title、summary、topic、season、chapter、part、order、related，最后一个是目标 id 到中文推荐理由的表。order 是全站从 1 开始的候选次序，chapter 是专题内从 1 开始的篇序，season 为整数，part 为分组名。topic 为 neural、memory、roam。每个 H2 用 `{#stable-id}`。正文用 `[概念](book:slug#id)` 引用文章。总览插入 `{{< map >}}`，Mermaid 围栏之后写中文图注。

- [x] 记录公开案例出处、专题大纲和专业科普写作要求。原有博客风格分析单独保存在本地。
- [x] 在 `manuscripts/` 写 15 篇，检查 `assert sorted(order)==list(range(1,16))`，7、14 为漫游，主线有总览、隐藏层和训练实作。逐篇校对图、假设、数学与来源。
- [x] 对照设计稿独立复核最终文本和来源，记录证据并提交稿件与编辑资料。

### Task 2: 排期、版本和静态构建

**Files**　`scripts/library.py`、`scripts/diagrams.py`、`tests/test_library.py`、`reviews/<id>.json`、`requirements.txt`。

**Interfaces**　`python3 scripts/library.py preview` 展示全部核准稿。发布用 `release --previous FILE --day YYYY-MM-DD` 或显式 `--first`。读入 Task 1 稿件和独立复核记录，写入暂存内容、构建输出及 `releases.json`。

- [x] 用临时稿先测 `test_schedule`、`test_revision`。断言同日清单不变，跨日只加一篇，周日只选漫游，改正文或图使核准过期。
- [x] 实现 `select(books, previous, day)`，已发版本按核准记录保留，写下稳定路径、实际发布日与版本。隔离草稿和随文资产，失败时保留原输出。
- [x] 用主题内置 Mermaid 预渲染可放大的本地 SVG。用 `python3 -m unittest discover -s tests` 验证测试通过后本地提交。

### Task 3: Hugo 阅读站点

**Files**　`hugo.toml`、`go.mod`、`layouts/`、`assets/`、`data/`、`static/images/`。

**Interfaces**　仅用 Task 2 提供的文章集合生成首页、专题、正文、清单、漫游、全文检索、RSS 和站点地图。文章地址为 `/read/<id>/`。

- [x] 核对首页图解、搜索、专题树、神经网络地图的全部节点与文末推荐，按发布集合处理空链接和锚点，预览含首批所有稿件。
- [x] 建立局部滚动、可放大的图、目录和本地书签。用 Playwright 检查 `assert scrollWidth <= innerWidth`、暗色、关闭重开、禁用存储与键盘导航。
- [x] 检查生成文件中的站内链接、引用、图像、RSS 和搜索，修正后提交。

### Task 4: 日常创作与发布预演

**Files**　`scripts/editor.py`、`tests/test_editor.py`、`editorial/`、`ops/`、`.github/workflows/pages.yml`、`README.md`。

**Interfaces**　同一份题目与编辑指引输入 Codex 和 Cursor，命令可演练。检查通过后交给 Task 2。定时发布读取线上清单，首次用人工触发。

- [x] 测试库存 14、15、30，互斥与恢复，核查退修禁止入库。命令行模拟两种执行器，核对输入一致。
- [x] 实现分批补稿、独立复核、版本核准和本地 launchd 模板。为 GitHub Actions 配置串行构建、核对并部署选定目录。
- [x] 在隔离目录演练首次、重复、跨日、缺稿，核对十五篇与单日输出的差别，记录使用方法并提交。
- [x] 启动仅监听回环地址的独立验收服务，使用浏览器走通搜索、地图、正文、续读，记录验收地址与工作分支。

## 本机验收记录 · 2026-12-28

本地分支 `curiosity-v1`，[打开图书馆](http://127.0.0.1:1313/)。全新检出构建出 22 个 HTML 页面，含 15 篇核准稿和 17 张 Mermaid 图的宽窄两版。神经网络地图 9 个节点可点击，另有 2 个待更新。浏览器在 320、912、1440 像素下逐页检查，关掉重开后能接着读到“用纸笔算一遍”。

在临时目录连续演练 15 天，首日只发布总览，两次周日各发布一篇漫游。两种写稿命令和线上清单响应均使用本地模拟，图表实际渲染。真实模型调用、定时备稿和线上部署留待启用。[验收步骤](../../../README.md) · [备稿操作](../../../ops/editor.md)
