+++
title = "本地跑一次 MCP 通信，为什么多印一行日志就坏了？"
summary = "一个 Python 文件启动两个进程。发四行，收三行，终端上还多一行。把那行启动日志挪个地方，看看程序连目录都没查，怎么已经读错了答复。"
topic = "agent"
season = 1
chapter = 10
part = "用 MCP 接入工具"
order = 70
related = { "mcp-init" = "在四条发出的消息里找一找，为什么有一条不用等答复？", "mcp-tools" = "目录快照可以放在文本里，换成结构化结果要怎样核对？", "agent-loop" = "把收到的目录送给下一轮，怎样让程序自己选出第五张纸片？" }
+++

你给查目录的程序加了一行启动日志。单独运行，终端里出现 `catalog v7 ready`，表示第七版目录准备好了。换成由编辑助手启动它，连第一条答复都读不出来了。

助手和目录程序约好用模型上下文协议（MCP）通信。助手等着按 JSON 这种数据格式读一条消息，收到的第一行却是那句写给人看的“准备好了”。本来要印到屏幕上的字，怎么跑进了助手的回信里？

可以在自己电脑上重现这个故障。我们只查一份写死的教学目录，查完进程就退出。先把正常的一趟跑通，再改那一声招呼的去处。两趟用同一个文件，同一份目录，连请求编号都不改。

## 谁在读“印到屏幕上”的字？ {#pipes}

一个运行中的程序叫一个进程。这次由扮演客户端的父进程启动子进程，让后者扮演目录服务器。父进程可以把子进程平时用来接收键盘输入的通道接到自己手上，也可以把子进程往外印的字接过来读。连接程序的这种通道叫管道。

按 MCP `2025-11-25` 版的 `stdio` 传输约定，从子进程这头看，标准输入 `stdin` 接收协议消息，标准输出 `stdout` 发出协议消息。还留有一路标准错误 `stderr`，用来写运行记录，普通的启动消息也可以写在那里。

```mermaid
flowchart LR
  A["父进程写四行"] --> B["标准输入"]
  B --> C["目录替身"]
  C --> D["标准输出三行"]
  D --> E["父进程读答复"]
  C --> F["标准错误一行"]
  F --> G["终端显示日志"]
```

从目录替身沿两条线数，两路一共写出四行字，父进程负责读答复的地方只收到三行。顺着“标准错误”这条线，启动日志直接去了终端。父进程读完再印给编辑看的那句话，走的是父进程自己的标准输出，图里没有把它算进子进程的账。

## 用一份文件把两头接起来 {#run}

把下面整段按原有缩进存为 UTF-8 文本 `desk.py`。在这个文件所在目录打开终端，用 Python 3.11 或更新版本运行 `python3 desk.py`。若平时用 `python` 启动相应版本，就运行 `python desk.py`。只用标准库，不联网，不读写稿件。

这段代码有点长，先找两处就够了。`serve` 里第一句 `print` 决定启动日志写到哪里，`ask` 里的 `json.loads` 负责读答复。想先弄清哪一行该由谁读，可以先看代码后面那张请求和答复的对照表。

再翻到代码最底下。第一次运行时没有附加参数，程序走 `else`，用同一个 Python 解释器把这个文件再运行一次。第二次多带了一个词 `serve`，从此专门读请求、写答复。正是这个分支拦住了第三次启动。

```python
import json
import subprocess
import sys
from threading import Timer

V = "2025-11-25"
TOOL = {
    "name": "list_sections",
    "inputSchema": {
        "type": "object",
        "properties": {"slug": {"type": "string"}},
        "required": ["slug"],
        "additionalProperties": False
    }
}
BOOK = {"slug": "training", "version": "v7", "sections": {
    "one": "第一个权重怎样从 0.3 变成 0.3072？",
    "fifth": "第五张纸片该听哪一个网络的？"
}}


def send(pipe, **fields):
    text = json.dumps({"jsonrpc": "2.0", **fields}, ensure_ascii=False)
    pipe.write((text + "\n").encode("utf-8"))
    pipe.flush()


def serve():
    print("catalog v7 ready", file=sys.stderr, flush=True)
    steps = ["initialize", "notifications/initialized",
             "tools/list", "tools/call"]
    for expected in steps:
        line = sys.stdin.buffer.readline()
        if not line:
            return
        req = json.loads(line)
        if req["method"] != expected:
            raise ValueError("没有按练习的顺序发送")
        if expected == "initialize":
            data = {"protocolVersion": V, "capabilities": {"tools": {}},
                    "serverInfo": {"name": "catalog", "version": "0.4.0"}}
        elif expected == "notifications/initialized":
            continue
        elif expected == "tools/list":
            data = {"tools": [TOOL]}
        elif req["params"] == {"name": "list_sections",
                               "arguments": {"slug": "training"}}:
            text = json.dumps(BOOK, ensure_ascii=False)
            data = {"content": [{"type": "text", "text": text}]}
        else:
            raise ValueError("练习只接受指定查询")
        send(sys.stdout.buffer, id=req["id"], result=data)


def client(p):
    def ask(n, method, params):
        send(p.stdin, id=n, method=method, params=params)
        line = p.stdout.readline()
        if not line:
            raise EOFError("还没读到答复，管道已关")
        reply = json.loads(line)
        if reply["id"] != n:
            raise ValueError("答复编号不符")
        return reply["result"]

    info = ask(1, "initialize", {
        "protocolVersion": V, "capabilities": {},
        "clientInfo": {"name": "desk", "version": "1.2.0"}
    })
    if info["protocolVersion"] != V or "tools" not in info["capabilities"]:
        raise ValueError("版本或能力不符")
    send(p.stdin, method="notifications/initialized")
    tool = ask(2, "tools/list", {})["tools"][0]
    if tool["name"] != "list_sections":
        raise ValueError("工具名不符")
    args = {"slug": "training"}
    result = ask(3, "tools/call", {"name": tool["name"], "arguments": args})
    if result.get("isError"):
        raise ValueError("查询失败")
    book = json.loads(result["content"][0]["text"])
    if book["slug"] != args["slug"]:
        raise ValueError("文章短名不符")
    print(book["version"], book["slug"], "#fifth", book["sections"]["fifth"])


if sys.argv[1:] == ["serve"]:
    serve()
else:
    cmd = [sys.executable, __file__, "serve"]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE) as p:
        limit = Timer(5, p.kill)
        limit.start()
        try:
            client(p)
            p.stdin.close()
            if p.wait() != 0:
                raise RuntimeError("子进程异常退出")
        finally:
            limit.cancel()
```

在普通终端里可以看到下面两行。注意哪一句话里有标题，哪一句话只是报了个平安。

```text
catalog v7 ready
v7 training #fifth 第五张纸片该听哪一个网络的？
```

把第一行和第二行对照一下。第一行由子进程启动时写出。把这一条 `print` 注释掉，第二行仍能完整出现。第二行由父进程读完答复后写出，`fifth` 是程序员事先选定的键，后面那串题目才是它从答复里读到的。这里没有让模型猜小节，更没有测过线上链接。

## 发四行，为什么只读三行？ {#lines}

先看 `send`。每次调用都把一条消息写成 JSON，按 UTF-8 编成字节，放进管道。两条消息靠换行符分开。一条消息中间不能真换行。标题里即使有一处换行，`json.dumps` 也会把字符串里的那个符号写成反斜杠和字母 `n`，等另一端解析时再恢复。末尾另加的 `"\n"` 才是这条消息的终点。

写完还做了一次 `flush`，把缓冲区里等着一起送出的字节推过去。要是小小一条请求还攒在父进程手中，父进程就开始等回信，另一端可能连题目都没看见。这里配了个五秒计时器，万一演示卡住，会尝试结束这个子进程。五秒是给整场练习选的时间，协议没规定用这个数。

回到 `client`，用铅笔圈出三处调用 `ask` 的地方。每一处发一行，再从 `p.stdout` 读一行，拿收到的编号和自己发的比。两次 `ask` 之间还夹着一行直接调用 `send` 的代码。

| 父进程送去什么 | 子进程交回什么 |
| --- | --- |
| 1 号，请求初始化 | 版本和工具能力 |
| 就绪通知，无编号 | 跳过答复 |
| 2 号，问工具清单 | 一份工具说明 |
| 3 号，按短名查目录 | 两个小节的标题和标识，附短名与版本 |

顺着第二行去找子进程里的 `continue`。这条[就绪通知](book:mcp-init#ready)不需要回答，双方都直接去看下一条。假如父进程在这里多等一次，子进程正在等它发工具清单请求，两边就会一起停住。

如果想亲眼看见表里的每一笔，可以先在 `send` 里面找到 `pipe.write`，在它的上一行加一句 `print(text, file=sys.stderr, flush=True)`，和 `pipe.write` 左边对齐。再运行一次，看看多印了几行。

父子进程都用这个函数发消息，因而两头都留下了记录。用 `method` 找出四条发往服务器的消息，用 `result` 找出三条回信。把七行里的编号依次抄下，应该得到 `1、1、空、2、2、3、3`。开头那句问候在另一边启动时才印，不一定排在所有记录之前。这里只用自编数据，别把整段记录的办法照搬到有私人来信的程序上。做完这一步，删掉刚加的那行。

这次只用了[工具结果里的文本](book:mcp-tools#result)。外面那次 `json.loads` 读出答复的编号和结果，内层的 `text` 还是字符串。这份自拟工具恰好约定用 JSON 字符串装目录，所以又解析了一次。别的工具要是交回来一段普通文字，照着再解析一次反而会出错。

## 故意把启动日志挪错地方 {#log}

在 `serve` 开头，把 `print("catalog v7 ready", file=sys.stderr, flush=True)` 里的 `file=sys.stderr, ` 删去，留下 `flush=True`。保存，再跑原来的命令。正常情况下，这回会在父进程的 `json.loads(line)` 附近见到 `JSONDecodeError`。

先别去改文章名。第一笔请求问的是协议版本和能力，还没轮到 `training`。子进程最先写出的 `catalog v7 ready` 跑进了标准输出。父进程按行收信，第一行的第一个字母是 `c`，连 JSON 的开头都认不出来。哪怕正确的初始化答复已经紧随其后，它也没有机会读到。

恢复 `file=sys.stderr`，再把 `send(sys.stdout.buffer, id=req["id"], result=data)` 里的编号改成 `req["id"] + 1`。这一回 JSON 读得出来，父进程却会报“答复编号不符”。两次故障的区别可以直接在纸上圈出来，一次卡在读懂这一行，一次卡在把它配给正确的请求。

## 哪些事还没试过？ {#limits}

把编号也恢复，确认标题重新出现。服务器替身只接受预先排好的四步。配对的客户端也做了取巧的假设，拿到清单，只检查第一项就决定往下走。遇到意外输入会抛出 Python 异常。真正的服务得检查请求、处理不同参数，按协议返回合适的错误。真正的客户端还可能在等待答复时先碰到别的合法消息，不能见到下一行就认定是自己的回信。

最后找一下程序是怎么告别的。这里没有再发一条名为 `shutdown` 的消息。父进程做完工作，关闭通往子进程的输入管道，再等它退出。这个教学替身走完四步就会自行结束，可能比父进程关管道还早。正常跑完用不着计时器来收场。

这次可以交给编辑的一条排查办法倒是很具体。若第一笔答复就读不出来，先分开接住子进程的两路输出，看看那句开机问候跑到了哪儿。标准错误里有字，目录照样可能查得很好。

## 参考资料 {#refs}

- Model Context Protocol 项目组，2025-11-25 版 [Transports](https://modelcontextprotocol.io/specification/2025-11-25/basic/transports) 的 stdio 和 [Lifecycle](https://modelcontextprotocol.io/specification/2025-11-25/basic/lifecycle) 的 Initialization、Shutdown 与 Timeouts，说明进程方向、消息分行、通知和连接结束方式。[Tools](https://modelcontextprotocol.io/specification/2025-11-25/server/tools) 的 Listing Tools、Calling Tools、Text Content 与 Error Handling 供对照教学替身。
- Python 软件基金会，标准库文档 [subprocess](https://docs.python.org/3/library/subprocess.html) 的 Popen、PIPE、wait 与 kill，[sys](https://docs.python.org/3/library/sys.html#sys.stdin) 的标准流及二进制缓冲区，[threading](https://docs.python.org/3/library/threading.html#timer-objects) 的 Timer objects。五秒限时只用于这份固定输入的演示。
- Python 软件基金会，[json](https://docs.python.org/3/library/json.html) 的 dumps 与 loads、[print](https://docs.python.org/3/library/functions.html#print) 的 file 与 flush，核对序列化、反斜杠和输出去向。
