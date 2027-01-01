+++
title = "MCP 工具回了 result，怎么还是没查到目录？"
summary = "少写一个字母，两笔查询分别错在工具名和文章名。对照服务器回来的两种消息，判断该重看工具清单，还是该翻回读者寄来的旧地址。"
topic = "agent"
season = 1
chapter = 9
part = "用 MCP 接入工具"
order = 69
related = { "mcp-init" = "怎么确认这条连接上可以先问工具清单？", "tool-contract" = "参数符合格式，怎样再确认查到的是要找的那篇文章？", "training" = "核对两个小节，哪一节真正回应了读者说的第五张纸片？" }
+++

读者来信说，教程里“第五张纸片”的链接打不开。编辑请助手先列出这篇教程的所有小节。要把这句话送给目录服务器，得写对两个名字。

- **用什么工具？** `list_sections`，意思是列出小节。
- **查哪篇文章？** 来信附的地址是 `/read/training/#gray`，里面的 `training` 就是文章短名。

试着各漏写一个字母。第一次，工具名写成 `list_section`，服务器回了一条错误消息。第二次，工具名写对了，文章名却写成 `traning`。这次回信里居然有 `result`，也就是“结果”。两次都没拿到目录，怎么回信还分两种？

## 先别填书名，问问对方收什么 {#list}

编辑软件里的客户端按模型上下文协议（MCP）向服务器发请求。下面用 `2025-11-25` 版规范编一组消息，用 v7 表示这次练习的目录版本。双方已完成[初始化](book:mcp-init)，服务器说它支持工具。`1` 号请求已经用过，接下来从 `2` 号开始记。

每组消息先放请求，后放答复。看 `id` 就能把两者配成一对，`method` 写的是请对方办什么事。先猜猜 `tools/list` 列出来的是一排小节还是一排工具？

```json
{"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}}
```

```json
{
  "jsonrpc": "2.0",
  "id": 2,
  "result": {
    "tools": [
      {
        "name": "list_sections",
        "description": "按文章短名读取目录快照，只读",
        "inputSchema": {
          "type": "object",
          "properties": {"slug": {"type": "string"}},
          "required": ["slug"],
          "additionalProperties": false
        }
      }
    ]
  }
}
```

从 `result` 找到 `tools`，方括号里只有一件工具。此时可以抄下函数名，却没法替读者选小节。这笔请求甚至没提到 `training`。

若同一层还出现 `nextCursor`，手里的清单就可能还没抄完。接着发一笔新的 `tools/list`，换一个请求编号，把收到的值原样放进 `params` 的 `cursor` 里。它叫游标，翻页时当记号用，即使它长得像数字也别自己加一。这次回信里没有 `nextCursor`，按这一页收尾。

`inputSchema` 是工具给参数定的格式，用 JSON Schema 书写。`type` 要求整份参数是个对象，`properties` 规定 `slug` 的值要写成字符串。把 `required` 一行遮掉试试。现在给一个空对象，压根没有 `slug` 可供检查，余下的规则都不反对。要让这个名字非填不可，靠的正是刚遮住的那一行。

不妨把 `slug` 的值改成数字 `7`。外面的对象还在，名字也没写错，可值的类型不合，过不了 `properties` 这一关。把数字改成带双引号的 `"7"`，这道检查又能通过。服务有没有一篇短名就叫 `7` 的文章，还得另查。

最后一行把没列出来的字段挡在外面。填好短名再添一项读者邮箱，照样过不了关。相反，`{"slug":""}` 能通过这几条格式检查，空串也是字符串。实际服务还得决定这个短名能不能用。工具描述里的“只读”同样得由程序和权限落实，不能靠写上两个字来保证。

## 哪一个名字该填进 method？ {#call}

下两笔都请服务器调用工具，外层 `method` 都写 `tools/call`。进了 `params` 才填工具名 `name`，再往里一层，`arguments` 装的是刚才那套格式要检查的对象。先试少了末尾字母的工具名。

```json
{
  "jsonrpc": "2.0", "id": 3, "method": "tools/call",
  "params": {
    "name": "list_section",
    "arguments": {"slug": "training"}
  }
}
```

```json
{
  "jsonrpc": "2.0", "id": 3,
  "error": {"code": -32602, "message": "未知工具 list_section"}
}
```

服务器懂得 `tools/call`，可在自己的工具表里找不到这个名字。这里仿照规范的未知工具示例回了一个 JSON-RPC 错误，编号仍是 `3`。单凭 `-32602` 猜不出漏了哪个字母，还得对照 `message` 和工具清单。这个服务器在分配调用时就退了回来，查书的那段程序没收到活儿。

要是下一步请模型帮忙纠正拼写，给它看哪些材料最省事？把第二号的 `name` 和第三号的 `params.name` 上下对齐，差的那一个 `s` 就露出来了。把整篇文章抄过去，反倒很可能一次也找不到这个函数名。若工具清单里根本没出现过相近的名字，可以问问清单是否已变，或者检查拿到的是不是正确那台服务器的清单。

## 这一次为什么把错误装进了结果？ {#errors}

现在改对工具名，故意漏掉文章名里的第一个 `i`。动手前可以先问问，`traning` 有哪一条违背了清单上的格式要求？

```json
{
  "jsonrpc": "2.0", "id": 4, "method": "tools/call",
  "params": {
    "name": "list_sections",
    "arguments": {"slug": "traning"}
  }
}
```

```json
{
  "jsonrpc": "2.0", "id": 4,
  "result": {
    "content": [
      {"type": "text", "text": "v7 没有 traning，请核对文章短名"}
    ],
    "isError": true
  }
}
```

几条格式要求都满足了。要发现这处错字，得知道 v7 到底收了哪些文章。我们让目录工具把“查不到这篇”作为执行错误报回来。请求和答复在协议上配成了一对，`result` 里面却有个 `isError`，值为真。若接收程序只检查外层有没有 `error`，它会把这次查书记成成功。

```mermaid
flowchart LR
  A{"外层有错误吗"} -->|有| B["三号，核对工具名"]
  A -->|有结果| C{"工具报错了吗"}
  C -->|是| D["四号，核对短名"]
  C -->|否| E["五号，再核实目录"]
```

图里只放了这三次 `tools/call` 的有效答复。用手遮住第四号里的 `isError`，沿第一处分叉走，第三号仍然能挑出来，第四号却会和第五号挤在一起。碰到必填项缺失、编号对不上或根本没回信，得另行处理，不能硬往图里塞。

`isError` 本身是可选的。按这一版的规则，省略它相当于没有报执行错误。假设工具作者只在 `text` 里写下“查无此文”，却忘了把 `isError` 设为真，读得懂中文的人明白出了什么事，按字段走的程序却会继续往下。这就是值得留给工具作者的一道测试题。

规范区分请求本身有问题和工具执行过程中报错。已知工具对输入作进一步核验，发现日期超出可用范围，也可以用执行错误把原因交回来。看见“参数”两个字就一律归入协议错误，会漏掉这类回信。

## 第五号有两份目录，能算两次核实吗？ {#result}

回到旧地址 `/read/training/#gray`，中间这段明明是 `training`。编辑准许的范围仍是只查这篇。按原地址纠正拼写，换个编号再发一次。

若把来信里的旧地址也擦掉，只剩“第五张纸片”几个字，做法就得变。另一篇谈隐藏层的文章[也有一张灰纸片](book:hidden#grey)。认出题材，离选准一篇文章还差一步。在只准查指定文章的约定下，先请编辑补上原链接，比挨个拿相近的名字去试合适。下面保留原信里的旧地址。

```json
{
  "jsonrpc": "2.0", "id": 5, "method": "tools/call",
  "params": {
    "name": "list_sections",
    "arguments": {"slug": "training"}
  }
}
```

```json
{
  "jsonrpc": "2.0", "id": 5,
  "result": {
    "content": [
      {
        "type": "text",
        "text": "{\"slug\":\"training\",\"version\":\"v7\",\"sections\":{\"one\":\"第一个权重怎样从 0.3 变成 0.3072？\",\"fifth\":\"第五张纸片该听哪一个网络的？\"}}"
      }
    ],
    "structuredContent": {
      "slug": "training",
      "version": "v7",
      "sections": {
        "one": "第一个权重怎样从 0.3 变成 0.3072？",
        "fifth": "第五张纸片该听哪一个网络的？"
      }
    },
    "isError": false
  }
}
```

从下往上看，工具没有报错。`structuredContent` 里能按字段直接取出版本和小节。再往上，带着一串反斜杠的 `text` 让同样的内容又出现了一遍。它要把一整份 JSON 装进一个字符串，里面的双引号就得标明是正文的一部分。为了照顾只读文本的旧客户端，规范建议给结构化结果也附上这份文字。

把两份里的 `fifth` 各圈一次。它们来自同一笔查询。假如一处写 v7，一处写 v6，合适的动作是停下来查哪一步拼错了版本。即使两处完全相同，也只拿到一份来源。

再换一道题。让同事在两份里都把 `slug` 改成 `hidden`，回信编号和标题全部照旧。查编号、查执行错误、查两份表示是否一致，这三步都能通过。把 `structuredContent.slug` 拿回去和第五号的 `arguments.slug` 比，才看得出回来的目录属于别篇。核对工具结果时，不妨总给原先的问题也留个位置。

把四笔请求按编号排在一起。第二号拿到工具说明，第三号要回看清单，第四号要回看旧地址，第五号才拿到了可以比对的标题。目录工具只执行了第四、五号两次查询。第三号连工具名都没写对，在服务器分派任务时就被退回了。

目录只有 `one` 和 `fifth` 两项，第二项正好提到第五张纸片。给编辑的候选可以写成 `/read/training/#fifth`，附上 v7 和原题名。读者的浏览器有没有真的跳过去，还得靠另一次验证。到这里，原稿一个字也没动。

## 参考资料 {#refs}

- Model Context Protocol 项目组，2025-11-25 版 [Tools](https://modelcontextprotocol.io/specification/2025-11-25/server/tools)，Protocol Messages、Tool Result、Error Handling 与 Security Considerations，对应工具发现、调用、文本与结构化结果、两类错误及参数检查。
- 同版 [Schema Reference](https://modelcontextprotocol.io/specification/2025-11-25/schema) 的 CallToolRequestParams 与 CallToolResult，核实工具名、参数和 `isError` 省略时的含义。
- 同版 [Pagination](https://modelcontextprotocol.io/specification/2025-11-25/server/utilities/pagination)，Response Format、Request Format 和 Implementation Guidelines，核对游标与末页判断。
- JSON Schema 项目组，[Object](https://json-schema.org/understanding-json-schema/reference/object)，Properties、Additional Properties 和 Required Properties，核对必填项与额外字段。文中未找到短名的处理方式由示例目录服务自行约定。
