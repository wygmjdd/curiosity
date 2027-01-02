# 在 Mac 上备稿

在仓库根目录按 [README](../README.md) 装好预览环境。选用已在本机登录的 Codex CLI 或 Cursor CLI。先用 `codex exec --help` 或 `cursor-agent --help` 核对命令。Cursor 也认 `agent`，需要支持 `-p --mode ask --output-format text`。两者只要有一个就能独立完成写稿和复核。

## 先看库存

首发前用 `--first`。首发后用 `--previous` 指定最近一次成功发布的清单。线上地址和本地副本用同一套校验。读取失败时先检查清单和网络。

```sh
.venv/bin/python scripts/editor.py --first --dry-run
.venv/bin/python scripts/editor.py --previous https://ai.biyego.com/releases.json --dry-run
.venv/bin/python scripts/editor.py --previous .build/release/releases.json --dry-run
```

前两条分别适合首发前和首发后，第三条用于本地发布演练。只看计划用 `--dry-run`。想在临时目录演练两个执行器，运行 `.venv/bin/python -m unittest discover -s tests -p test_editor.py`。测试用假命令、临时稿件和真实的 Mermaid 渲染器。

## 补稿和退修

以下两条任选一条，会按需调用本机模型。每篇先写稿，再换一个工作目录和新会话复核。单次会话限时 30 分钟。默认用 Codex，每批最多三篇。

```sh
.venv/bin/python scripts/editor.py --previous https://ai.biyego.com/releases.json --engine codex --batch 3
.venv/bin/python scripts/editor.py --previous https://ai.biyego.com/releases.json --engine cursor --batch 3
```

库存只计版本与核准记录相符、清单中尚未发布的稿件。低于 15 篇开始补稿，每次完成一批后继续执行同一条命令，直到有 30 篇。另一进程已经备稿时，本次退出。

两个执行器共用[编辑指引](../editorial/prompt.md)、季纲、知识地图和好奇心清单。新稿和修订稿采用专业科普口吻。旧稿用于核对概念和链接，公开博客按需作为具名案例引用。每七篇里第七篇备漫游，其余按前置知识安排主支线。实际日期由发布清单和上海当天决定。

写稿和复核时，脚本会把仓库里的[平叙写作规范](../.agents/skills/curiosity-plain-zh/SKILL.md)分别复制到两个会话的临时目录。修改规则时只需更新仓库里的这份文件，无需另行安装。若本机还装有 `~/.agents/skills/humanizer-zh/SKILL.md`，脚本会一并复制，用于去 AI 味。

列提纲时先确定哪一步需要配图。脚本会渲染 Mermaid。若提示 `缺少图片 three.png`，初稿已保存在 `manuscripts/<id>/index.md`。编辑按文中的数据作图，或核对原图出处和使用许可，把图片按引用的文件名放在初稿旁。重跑原命令，会从复核继续。

核查结果见 `reviews/<id>.json`。退修后按证据修改稿件，已发布文章沿用小节锚点、专题和篇序，补上扉页的 `revision`。只重审一篇可用下面的命令，将 `training` 换成目录名。

```sh
.venv/bin/python scripts/editor.py --previous https://ai.biyego.com/releases.json --engine cursor --review training
.venv/bin/python scripts/library.py preview
```

复核会话逐张查看随文图片、Mermaid 图和流程图的手机版，在 `evidence` 中记下随文图片的文件名、核对方法和结果。脚本检查通过记录中的来源链接、图片文件名和稿件版本，写记录前再对照一次完整文件。通过后，按终端列出的稿件目录和复核记录一起检查并提交。公开仓库中可以提前读到备稿。

若任务中断，重跑原命令。已落盘的稿件从复核继续，人工修改以稿件目录为准。原样退修的稿件会等编辑处理。执行器中途退出时，零散输出保留在 `.local/editor/*.partial`，重跑会重新执行未完成的步骤。`draft.txt` 存完整的待审初稿，`refill` 记住补到 30 篇的目标。

## 配置 launchd 模板

[模板](com.biyego.curiosity.editor.plist) 设为每天 Mac 当地时间 09:15 查库存，默认带 `--dry-run`。先将模板复制到本地，核对 CLI 与 Go 所在目录，日志写到 `.local/editor.log` 和 `.local/editor.err`。

```sh
mkdir -p .local
sed -e "s|__ROOT__|$PWD|g" -e "s|__BIN__|$HOME/.local/bin|g" ops/com.biyego.curiosity.editor.plist > .local/editor.plist
plutil -lint .local/editor.plist
```

在本地副本里调整 PATH、执行器、时间和清单。准备好定时调用模型时，删去 `<string>--dry-run</string>`。登录信息使用 CLI 自己的本地配置。以下命令分别用于当前登录会话启用和停止，修改配置后先停止再启用。

```sh
launchctl bootstrap "gui/$UID" "$PWD/.local/editor.plist"
launchctl bootout "gui/$UID/com.biyego.curiosity.editor"
```
