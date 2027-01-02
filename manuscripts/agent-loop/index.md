+++
title = "同一份目录，Agent 为什么连查三遍？"
summary = "用 Python 函数代替模型，比较正常传回目录和漏传目录的两次运行。数一数模型做了几次选择，工具读了几回目录，看看模型在哪一轮能报出候选地址。"
revision = "开头说明目录为何查了三遍，用过滤标题的实验区分没查过和查不到。"
topic = "agent"
season = 1
chapter = 2
part = "从一次工具调用开始"
order = 62
related = { "agents" = "对照报错单和原文，列出编辑判断要不要改链接的依据。", "training" = "改掉代码里要找的几个字，试着定位讲第一个权重的那一节。" }
+++

编辑请 AI 助手找一个链接。

> 那篇讲神经网络训练的教程里，有一节标题带“第五张纸片”这几个字。帮我找出这一节的链接。

编辑告诉助手，教程的短名是 `training`。助手可以用 `list_sections` 工具列出文章的小节。下面这次运行中，程序没有把查到的目录传给模型，模型连续三轮提出了同样的请求。每行开头的数字表示第几轮。

```text
1 list_sections training
2 list_sections training
3 list_sections training
```

工具第一回就读到了目录，后两回也没报错。三轮机会用完了，编辑还没拿到链接。

排查时，可以把工具的返回值和下一轮模型实际收到的内容并排放在屏幕上。这次左边有两行标题，右边只有原来的任务。模型每次都从头开始选。

## 两轮选择，一次查询 {#round}

这次从教程里只摘出两个小节，跟[报错单上的练习目录](book:agents#ticket)一样。一个讲第一个权重，另一个讲第五张纸片。后者的链接末尾是 `#fifth`，井号后面的字母用来定位这一节。

正常运行时，语言模型第一次提出“给我训练篇的目录”。程序收到请求，核对工具名和参数，取回两行标题。第二次，程序把结果连同任务交给模型，模型就能从中选出 `fifth`。

把“拿着现在的材料做一次选择”算作一轮。这一定义下，前后一共两轮，中间只动用一次目录工具。这里每轮最多提出一项操作。实际接口也可能一次返回多项工具请求，那时两个计数更容易混在一起。

```mermaid
flowchart TD
    A["第一轮，提出查目录"] --> B["程序取回两行"]
    B --> C["把结果送进第二轮"]
    B --> D["第二轮仍只见原题"]
    C --> E["给出一条候选"]
    D --> F["再次要求查目录"]
```

沿图中两条路走到“取回两行”，工具都查到了目录。要分清两次运行，还得记录下一轮输入里有几条小节标题。左边有两条，右边一条也没有。

## 把模型换成一条看得见的规则 {#run}

这次用一条固定规则代替模型。手里没有目录就要目录，有了目录就在标题里逐字找“第五张纸片”。恰好找到一项才提建议，其余情况请编辑补线索。这样，同一份输入总会得到同一个选择，便于排查循环。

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

负责跑循环的 `run` 则有两份职责。见到查目录的请求，核对文章名，只对训练篇开放这项操作。见到建议，核对先前取到的标识再交出去。跳过查询直接报出正确答案，程序也会返回“没有目录证据”。

## 只改一行，复现开头的三次查询 {#lost}

把 `op, arg = decide(page)` 改成 `op, arg = decide(None)`，别动查目录的代码。再运行一次。开头那三行下面会多出一句“次数用完”。

这次目录仍然好好地放在 `page` 里。你可以在给它赋值的下一行加一句 `print(len(page["sections"]))`，缩进和赋值那行相同。每次查询下面都会印出一个 2。可下一轮做选择时，送进去的永远是“还没拿到”。就算把三轮上限改成三十轮，也只会再多读二十七次。

恢复原来的 `decide(page)`，再把最后一行里的 `run(choose)` 改成 `run(choose, limit=1)`。这回程序拿到了目录，却没有机会再选一次。第一轮成功读完数据，仍会用完次数。这是另一种故障，拿它和刚才那三行比较，可以判断该查数据传递，还是先看轮数给够没有。

这段程序能查出标识是否存在，却查不出选中的小节是否符合题意。把 `choose` 中的 `hits[0]` 换成 `"one"`，恢复三轮上限。程序会交出 `#one`，那个小节讲的是[第一次更新权重](book:training#one)。要拦下这样的结果，交卷时还得核对读者的要求。

## 查不到和没查过怎么区分？ {#empty}

假设程序在每次查询后只把带有“灰色”两个字的标题递给选择函数。训练篇的正文提到了灰色纸片，练习目录里的两个标题都没有“灰”字。过滤后，目录里就没有条目了。

要模拟这次过滤，可以在给目录赋值之后、下一轮开始之前，插入这行跟赋值语句对齐的代码。

```python
            page["sections"] = {}
```

把其他改动都还原，运行一遍。第一轮仍然查目录，第二轮会印出 `ask` 和“请补一段原文”。可以把查询结果想成一封回信。第一次调用时桌上空着，第二次桌上有个信封，里面是张白纸。收到白纸就知道程序查过了，只是没有标题符合过滤条件。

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
