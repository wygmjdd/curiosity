+++
title = "Agent 选对了小节，交卷前目录变了怎么办？"
summary = "在两次回放里让助手选同一个地址，其中一次在交卷前换掉目录。用 Python 离线验收六份样例，再亲手造一个能骗过程序的标题。"
topic = "agent"
season = 1
chapter = 15
part = "验证与实作"
order = 75
related = { "agent-loop" = "读目录和提建议分属哪两轮？把回放接回有轮数上限的循环。", "mcp-stdio" = "换成真正在另一个进程里工作的目录工具，哪些消息该送到标准输出？", "agent-evals" = "同一张报错单反复运行，怎么分开记最后的结果和走过的步骤？" }
+++

读者说旧链接失效了，想找一篇教程里讲[第五张纸片](book:training#fifth)的那一节。下午两点，AI 助手从目录里找到了一个链接，标题正好对得上。两分钟后，编辑打开助手推荐的链接，看到的标题却是《第五个参数怎样更新？》。

原来两点零一分，有人整理过目录。讲纸片的那一节换了地址，助手刚查到的地址又给了新写的小节。程序只检查链接能不能打开，就会放过这条指错路的建议。

接下来我们在本地演一次这两分钟。改名、挪动和时间都是为练习编的。你可以放心把同一份错误建议反复交给程序，图书馆里的原稿不会动。

## 先约好这张单子怎么判 {#rule}

读者报错的原链接是 `/read/training/#gray`。`training` 指明文章，井号后面是小节标识。练习中两版目录都没有 `gray`。助手得另找一个标识，把它接到同一篇文章的地址后面。

| 目录版本 | `#fifth` 指向哪一节 | 讲纸片的那节在哪儿 |
| --- | --- | --- |
| 两点查到的 v7 | 第五张纸片该听哪一个网络的？ | `#fifth` |
| 两点零一分改成的 v8 | 第五个参数怎样更新？ | `#paper` |

把读者的要求缩成一道便于判分的题。要找的标题里有连续五个字“第五张纸片”。若目录里恰有一行带这五个字，模型也选了这一行，才有可能把建议交上来。

再加一个条件。助手读目录和程序验收时，两次拿到的目录必须相同。发现差异，先请助手重查。这条约定故意定得很严，后面会算到它多挡了哪一份建议。

```mermaid
flowchart TD
    A["查到的目录有第五张纸片"] --> B["交卷时再查目录"]
    B --> C["两份目录不同"]
    B --> D["两份目录相同"]
    C --> E["退回重查"]
    D --> F["再核对标题和选择"]
```

沿着“两份目录相同”走到最后一格。假如助手选中了 v7 里另一节讲“第一个权重”的内容，前后目录再一致，标题也对不上。再沿着“两份目录不同”走一遍，开头那份过了时的建议就会被退回去。

## 把钟拨回两点 {#run}

要复现这种故障，不必真的让一位同事盯着秒针改稿。可以准备两份目录，第一次查询递旧的，第二次递新的。再准备两条模型答复，一条要目录，一条给出小节标识。把两摞纸各自按顺序发完，就重现了一次运行里能看见的往来。开发中常把这种做法叫作回放。

Python 标准库的 `Mock` 能扮演发纸的人。创建它时把一串值交给 `side_effect`，第一次调用拿第一项，第二次拿第二项。这里用两个替身，分别替模型和工具回答。它们各用各的顺序，换掉一个就能单看另一侧的行为。

将下面整段保存成 `review_link.py`，用 Python 3.11 或更新版本运行 `python3 review_link.py`。不需要外部服务。我们截取[执行循环](book:agent-loop#round)中“请求目录、给出建议”这一段，假设传入的目录已通过[工具格式检查](book:tool-contract)。两份目录独立保存，测试期间不修改其中的字段。

```python
from unittest.mock import Mock

lookup = ("list_sections", "training")
title = "第五张纸片该听哪一个网络的？"

def catalog(version, sections):
    return {"slug": "training", "version": version,
            "sections": sections}

v7 = catalog("v7", {
    "one": "第一个权重怎样从 0.3 变成 0.3072？",
    "fifth": title,
})
v8 = catalog("v8", {
    "fifth": "第五个参数怎样更新？",
    "paper": title,
})

def review(model, read):
    if model(None) != lookup:
        return "没有查目录"
    seen = read("training")
    if seen["slug"] != "training":
        return "文章不符"
    pick = model(seen)
    if read("training") != seen:
        return "目录有变"
    sections = seen["sections"]
    if "gray" in sections:
        return "旧标识仍在"
    hits = [key for key, text in sections.items()
            if "第五张纸片" in text]
    if len(hits) != 1 or pick != hits[0]:
        return "证据不足"
    return f"候选 {seen['version']} /read/training/#{pick}"

def replay(before, after, pick, first=lookup):
    model = Mock(side_effect=[first, pick])
    read = Mock(side_effect=[before, after])
    return review(model, read)

two = catalog("v7b", {"a": title, "b": "再试第五张纸片"})
for result in [
    replay(v7, v7, "fifth"),
    replay(v7, v7, "one"),
    replay(v7, v8, "fifth"),
    replay(v8, v8, "paper"),
    replay(two, two, "a"),
    replay(v7, v7, "fifth", first="fifth"),
]:
    print(result)
```

屏幕上会印出六行。

```text
候选 v7 /read/training/#fifth
证据不足
目录有变
候选 v8 /read/training/#paper
证据不足
没有查目录
```

第一行和第三行给模型发的纸完全相同。拿笔圈出程序里两次 `read("training")`，只有第二次拿到的东西不同。第三行的助手根本没见过新版。直接给它记一笔“选错标题”，下一位开发者很可能会去调提示词。

第四行才是重查后的那张单。这里手工另开了一次回放，把两个目录都换成新版，给模型换了一份选中 `paper` 的答复。程序没有替模型改答案。若只把第三行的 `"fifth"` 改成 `"paper"`，这份看似料事如神的建议仍会被退回。

第五行有两处命中。即使模型选了第一处，读者想看的是初次介绍还是后来重试，光看五个字定不下来。第六行则连工具都没问，开口就报答案。沿着程序往下读，它在第一次调用模型之后就结束了。

## 试着删掉一次检查 {#break}

找出 `if read("training") != seen` 和它下面的返回语句，暂时一起删掉。先在纸上写下会变的是哪一行，再跑程序。

只有第三行会变。原来挡在门外的过期建议，现在和第一行一模一样。眼下这六道题里，有两道应该给出候选，四道应该拦住。删除检查后，程序交出三份候选，多交的那一份会把读者送错地方。若每次测试都只喂第一道题，删掉这段检查也察觉不到。

把两行放回去，再给文件末尾加上这段。

```python
extra = catalog("v9", {**v7["sections"], "end": "附录"})
trick = catalog("v10", {"wrong": "这里不讲第五张纸片"})
print(replay(v7, extra, "fifth"))
print(replay(trick, trick, "wrong"))
```

附录跟纸片无关，旧建议仍然合用，程序却说“目录有变”。另一个标题明说不讲纸片，程序反而交出 `候选 v10 /read/training/#wrong`。试着把关键词拉长到完整标题，能挡住这次误收，又会放弃哪些改过措辞的好标题？

## 替身听得懂你在问什么吗？ {#calls}

还有一个容易放过的错误。把第二次查询的文章名故意拼错，改成 `read("traning")`。再跑一遍，屏幕上的八行答卷居然全没变。

给替身发纸时，我们只约定了递纸的次序。你问它要哪篇，它都照样递出手里的下一页。想看看程序真的问过什么，把 `replay` 里最后那句 `return review(model, read)` 换成以下三行。

```python
    result = review(model, read)
    print(read.call_args_list)
    return result
```

第一份记录是 `[call('training'), call('traning')]`，第二个名字少了一个字母。第六份记录却是 `[]`，正好可以核实那次抢答确实没动用目录工具。修好拼写后，前五份记录都应当是两次查 `training`。把传进去的参数也留给测试看，才有办法逮住这种给对了答案却问错了问题的程序。

## 编辑最后还要看什么？ {#limits}

这里可以分开记两本账。一本记程序有没有照约定办事。若计划只在目录完全相同时接收建议，添了附录就退回，程序守住了约定。另一本记编辑实际愿意收下哪几份。附录那道题，多花了一次核查的工夫。带有“不讲”的标题更麻烦，编辑若照单全收，读者还得再写一封信。

拿这组题去验收一个能[分头查资料的系统](book:multi-agent)，各位助手可以用不同办法找候选。收单时仍要问清楚它看的是哪一版、哪一篇、哪一行。几个助手一起读了旧目录，举手表决也变不出新版来。

这段回放能检验验收程序，没测过真实模型能不能选对，更没证明两点零三分的网页还会保持原样。若编辑真的准备改稿，还得在动笔时确认眼前这份稿件。开头那张单子上，与其只写“链接检查通过”，不如把核对过的标题和目录版本也抄下来。下次有人移动小节，接班的人就知道该查哪一行了。

## 参考资料 {#refs}

- Python 标准库，[Mock 类的 side_effect](https://docs.python.org/3/library/unittest.mock.html#unittest.mock.Mock.side_effect) 和 [call_args_list](https://docs.python.org/3/library/unittest.mock.html#unittest.mock.Mock.call_args_list)，按调用次序返回结果和核查实参。目录、时间线、函数接口和判分规则均为本文自拟。
- Anthropic，[Demystifying evals for AI agents](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)，对 trial、grader、transcript、outcome 的区分及代码判分的用法。文中回放固定了答复，不能从这几次运行估计模型成功率。
