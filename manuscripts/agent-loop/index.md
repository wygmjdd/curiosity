+++
title = "同一份目录，Agent 为什么连查三遍？"
summary = "让一段 Python 程序假扮模型，先正常跑两轮，再故意漏传一项结果。数一数模型做了几次选择，目录被读了几回，哪一步才有资格报出候选地址。"
topic = "agent"
season = 1
chapter = 2
part = "从一次工具调用开始"
order = 62
related = { "agents" = "报错单上还缺什么，才够编辑判断要不要改链接？", "training" = "改掉代码里要找的几个字，试着定位讲第一个权重的那一节。" }
+++

编辑请 AI 助手找一个链接。

> 那篇讲神经网络训练的教程里，有一节标题带“第五张纸片”这几个字。帮我找出这一节的链接。

助手可以用一个叫 `list_sections` 的工具列出文章的小节。编辑把教程的短名 `training` 也告诉了它。按说查一遍目录就够了，运行记录里却出现了三次同样的请求。每行开头的数字表示第几轮。

```text
1 list_sections training
2 list_sections training
3 list_sections training
```

工具第一回就读到了目录，后两回也没报错。三轮机会用完了，编辑还没拿到链接。

遇到这样的记录，很容易把提示词改成“已经查过的东西严禁再查”。先别急。把屏幕分成左右两边，左边放工具刚才吐出来的东西，右边放下一轮模型实际收到的东西。要是右边空着，模型凭什么知道自己查过？

## 把一次问答从中间掰开 {#round}

这次从教程里只摘出两个小节，跟[报错单上的练习目录](book:agents#ticket)一样。一个讲第一个权重，另一个讲第五张纸片。后者的链接末尾是 `#fifth`，井号后面的字母用来定位这一节。

先数一数，一切顺利时，助手里的语言模型要做几次选择。第一次，它提出“给我训练篇的目录”。程序收到请求，核对工具名和参数，取回两行标题。到这里，模型还没看见其中任何一个字。第二次，程序把结果连同任务交给它，它才有条件选中 `fifth`。

把“拿着现在的材料做一次选择”算作一轮。这一定义下，前后一共两轮，中间只动用一次目录工具。这里每轮最多提出一项操作。实际接口也可能一次返回多项工具请求，那时两个计数更容易混在一起。

```mermaid
flowchart TD
    A["第一轮，提出查目录"] --> B["程序取回两行"]
    B --> C["把结果送进第二轮"]
    B --> D["第二轮仍只见原题"]
    C --> E["给出一条候选"]
    D --> F["再次要求查目录"]
```

两条路在“取回两行”之前完全相同。只记工具是否成功，分不清这两次运行。再记一个小数目，下一轮输入里有几条小节标题，左边是二，右边是零。

## 把模型换成一条看得见的规则 {#run}

先把选择做得很笨。手里没有目录就要目录，有了目录就在标题里逐字找“第五张纸片”。恰好找到一项才提建议，其余情况请编辑补线索。这样，同一份输入总能换来同一个选择。排查循环时，省去了猜模型这回会怎么答的麻烦。

把下面这段完整代码存成 `loop.py`，用 Python 3.11 或更新版本运行 `python3 loop.py`。程序只读自己建的两行数据，不联网，也不用密钥。`v7` 是给这份练习目录起的版本号。编辑已经知道文章地址，程序只需交回版本号和要接在地址末尾的那一段。

```python
def list_sections(slug):
    return {"slug": slug, "version": "v7", "sections": {
        "one": "第一个权重怎样从 0.3 变成 0.3072？",
        "fifth": "第五张纸片该听哪一个网络的？",
    }}

def choose(page):
    if page is None:
        return "list_sections", "training"
    hits = [key for key, title in page["sections"].items()
            if "第五张纸片" in title]
    if len(hits) == 1:
        return "suggest", hits[0]
    return "ask", "请补一段原文"

def run(decide, limit=3):
    page = None
    for turn in range(1, limit + 1):
        op, arg = decide(page)
        print(turn, op, arg)
        if op == "list_sections" and arg == "training":
            page = list_sections(arg)
        elif op == "suggest":
            if page is None or arg not in page["sections"]:
                return "没有目录证据"
            return f"候选 {page['version']} #{arg}"
        elif op == "ask":
            return arg
        else:
            return "没有开放这项操作"
    return "次数用完"

print(run(choose))
```

实际输出应当是这三行。

```text
1 list_sections training
2 suggest fifth
候选 v7 #fifth
```

沿着变量 `page` 看一遍。进循环前，它的值是 `None`，表示还没拿到目录。第一轮给它赋值，下一次调用 `decide(page)` 时，里面已经有两行标题。负责做选择的 `choose` 没有自己的记事本。每一轮知道多少，都由外面传进来的那一个参数决定。

负责跑循环的 `run` 则有两份职责。见到查目录的请求，核对文章名，只对训练篇开放这项操作。见到建议，核对先前取到的标识再交出去。谁要是跳过查询，开头直接报出正确答案，也会得到“没有目录证据”。

## 只改一行，复现开头的三次查询 {#lost}

把 `op, arg = decide(page)` 改成 `op, arg = decide(None)`，别动查目录的代码。再运行一次。开头那三行下面会多出一句“次数用完”。

这次目录仍然好好地放在 `page` 里。你可以在给它赋值的下一行加一句 `print(len(page["sections"]))`，缩进和赋值那行相同。每次查询下面都会印出一个 2。可下一轮做选择时，送进去的永远是“还没拿到”。就算把三轮上限改成三十轮，也只会再多读二十七次。

恢复原来的 `decide(page)`，再把最后一行里的 `run(choose)` 改成 `run(choose, limit=1)`。这回程序拿到了目录，却没有机会再选一次。第一轮成功读完数据，仍会用完次数。这是另一种故障，拿它和刚才那三行比较，可以判断该查数据传递，还是先看轮数给够没有。

还有一种错，这段程序自己查不出来。把 `choose` 中的 `hits[0]` 换成 `"one"`，恢复三轮上限。程序会乖乖交出 `#one`。它确实见过这个标识，只是那个小节讲的是[第一次更新权重](book:training#one)。要拦下这样的结果，交卷时还得查题意。

## 查不到和没查过怎么区分？ {#empty}

有位同事觉得两行标题太长，想把每次查询的结果先过滤一遍，只把带有“灰色”两个字的标题递给选择函数。训练篇里明明有灰色纸片，留下的标题却有几行？

翻回代码，两个标题里连一个“灰”字也没有。模拟这次过滤，可以在给目录赋值之后、下一轮开始之前，插入这行跟赋值语句对齐的代码。

```python
            page["sections"] = {}
```

把其他改动都还原，运行一遍。第一轮仍然查目录，第二轮却会印出 `ask` 和“请补一段原文”。你可以在纸上画一个信封。第一次调用时桌上空着，第二次桌上放着一个信封，里面是张白纸。空信封也传回了消息，按刚才的过滤条件没找到一行。

在 Python 的条件判断里，`None` 和空字典都算假。外层字典还装着文章名和版本号，算真，里面装小节的那个空字典却算假。

假如把 `if page is None` 换成 `if not page or not page["sections"]`，只要信封里没字，程序就会把它当成从没收到过回信。刚才那三个重复请求又回来了。这个错误很隐蔽，两行标题都在时，改动前后连输出的标点都一样。给循环留一道“查询成功、结果为空”的测试题，就能把它抓出来。

## 真正接模型时，该保留哪几条记录？ {#records}

这段练习把任务里的文章名和关键词直接写在了函数里。换成语言模型，来信、允许使用的工具说明和前一轮的结果都要以它能接收的形式提供。`choose` 在这里扮演一个固定的测试替身，不能拿它的成绩说明模型会读懂多少种来信。

真实接口还得解决送错回执的问题。假设一轮同时要求查训练篇和损失函数篇，后发的请求先回来了。按到达顺序填两个空格，标题就串了。以 Claude 的客户端工具接口为例，请求里带有调用标识，送回结果时用 `tool_use_id` 对上这次调用。两个请求就算调的是同名工具，也有办法分清。

下次再看到一长串重复查询，挑出相邻两轮，在纸上各写一行。上一轮发出了哪项请求，拿回几行，下一轮收到了哪次调用的几行。若这三项都对得上，再看新材料里究竟有没有模型要找的东西。连着读了三页目录，每次拿到不同的一页，很可能是在正常翻页。

## 参考资料 {#refs}

- Hugging Face，[Understanding AI Agents through the Thought-Action-Observation Cycle](https://huggingface.co/learn/agents-course/en/unit1/agent-steps-and-structure)，Observation 一节说明怎样把工具反馈放回下一轮输入。本文用固定函数代替模型来复现实验。
- Anthropic，[Tool use with Claude](https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview)，客户端工具往返示例中的 `tool_use`、`tool_result` 及调用标识。代码用二元组约定动作，一轮只做一次选择。
- Anthropic，[Building effective agents](https://www.anthropic.com/engineering/building-effective-agents)，Agents 一节讨论来自环境的反馈、向人求助与最大迭代次数。三轮上限是本例的设置。
- Python 文档，[Truth Value Testing](https://docs.python.org/3/library/stdtypes.html#truth-value-testing)，空字典与 `None` 在条件判断中的取值。
