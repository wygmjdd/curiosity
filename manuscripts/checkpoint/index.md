+++
title = "编辑已经收到修订单，助手怎么还在等回信？"
summary = "把程序停在收单和回信之间，再让它跑一次。试试丢掉第一张回执、换掉候选地址，看看编辑的桌上最后会有几张单子。"
revision = "说明超时时收单方可能处于哪几种状态，以及重试时怎样用原编号避免重复登记。"
topic = "agent"
season = 1
chapter = 6
part = "搭建 Harness"
order = 66
related = { "context-budget" = "对照新旧两版，看看回查旧目录还要留哪些材料。", "agent-loop" = "对照连续三次查询的记录，核查上一次调用拿到了什么。", "tool-contract" = "程序重开后，按当前任务的授权核对能读哪些文章。" }
+++

编辑的待核清单里多了两张一模一样的单子。连打错的那个字都一样。

第一张存好的时候，负责递单的程序等了两秒，没等来回执。它把这件事记成“递交失败”，重来了一遍。第二回倒是立刻收到了回信。

两秒到时，程序只知道自己还没收到回信。编辑那边可能正在收单，可能早已收好，也可能压根没收到过请求。单凭超时记录分不清这三种情况。

## 先分清是哪一步超时 {#timeout}

沿用[第五张纸片的报错单](book:agents#ticket)。模型仍然只有读目录的工具，不能改原稿。这次给图书馆的练习程序加一本本地登记簿，专放通过检查、等编辑核对的候选。把单子写进这本簿子归外面的程序管。

如果 `list_sections("training")` 超时了，重读一次目录不会凭空多出一篇文章。不过这次读到的可能已经是新版，得核对版本。对方忙不过来时，紧接着再问几十遍，还会让它更忙。

可以给这次查询订一条小规矩。每次最多等两秒，第一次超时后歇半秒，第二次超时后歇一秒，第三次超时就交编辑处理。假设三次都等满，忽略其他开销，合计要花 2 + 0.5 + 2 + 1 + 2，也就是 7.5 秒。整件事若只剩六秒，就不能原样照搬。到 5.5 秒准备做第三次查询，最多还剩半秒。

每登记一次候选，编辑桌上就多一张单子。第一次如果已经登记成功，只是回执迟迟没到，再递一遍就可能多出一张。

## 抽走回执，扮一回收单人 {#receipt}

给这次登记取个编号 `R17`。暂且只给同一位编辑用，约好一件事领一个号，重试沿用旧号。同一张报错单若真的需要再拟一个新方案，要另领一个号。

编号得能分开两件结果相同的事。比如两位读者从不同的文章点进来，坏的是两处链接，恰好都应该去 `#fifth`。直接拿候选地址当编号，就会把两处修改合并成一条，编辑可能漏修一处。多人共用一本簿子，若各人从一号起编，还得连同谁的号一起查。

请同伴在你看不见的地方抛一次硬币。正面就把编号和候选记进簿子，反面什么都不做。无论哪一面，都别回信。你再递一遍原来那张单子。同伴这次按图办，假定第二次一定能办完。

```mermaid
flowchart TD
    A["又收到 R17"] --> B["簿上查无此号"]
    A --> C["已记相同候选"]
    B --> D["记下 R17"]
    C --> E["沿用原记录"]
    D --> F["簿上只有一条"]
    E --> F
```

先假设硬币是反面，从“簿上查无此号”走。第二次递单补上了一次登记。再假设是正面，另一路只需取出先前的记录。两条路最后都能出具回执。这幅图只画了原样重试的两种结果。

把同一件事重做几次，在约定的范围内只产生做一次的效果，这个性质叫**幂等**。这里数的是待核清单上的候选条数。请求可以来两次，日志也可以有两行。要是登记旁边还有一步“每来一次就发一封邮件”，这条规矩可没替邮件去重。

## 重开程序后沿用原来的编号 {#save}

假如 `R17` 只存在程序的临时变量里，程序中途退出，重开领到 `R18`，收单人就可能把这次重试当成另一件事，再加一行。

把足够接着干活的状态保存下来，叫作留一个检查点。试着在递出第一张单子**之前**写下这几项，合上电脑再翻开仍能读到。

| 要记的事 | 这次留下的值 |
| --- | --- |
| 做到哪一步 | 已拟好，登记待确认 |
| 本次登记号 | `R17` |
| 报错和证据 | `/read/training/#gray`，17 号资料袋里的 `v7` 目录 |
| 准备登记的候选 | `/read/training/#fifth` |

重开后先核对任务还在、授权还有效。若仍要办理这次登记，就照着检查点取出同一个号、同一份内容。等收到能对上编号和内容的回执，再把进度改成“已登记，待编辑核对”。要是回执刚到，改进度前又停了，下一次照样能从“登记待确认”接上。

这张表说的是递单人记得什么。簿子上到底有没有这一行，得听收单人的。倘若收单人既不能按号查，也没约好重复办理时怎么处理，拿着检查点照抄一次仍可能多出一张单子。这时应停下来请编辑核账。

## 两个程序同时登记，怎样避免重号 {#unique}

两个收单人可能同时查到空白，又各写一笔。可以把编号当作一行的主键，由数据库保证编号唯一。编号和候选写在同一行，一起存好或一起作废，避免断电后只存下编号。

把下面的代码存为 `receipt.py`，准备 Python 3.11 或更新版本，所用 SQLite 至少为 3.24，再运行 `python3 receipt.py`。每次登记都重新连接同一个临时文件。为看清重复时的行为，练习只存编号和候选标识，假定编辑、文章和版本都固定。

```python
import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

def record(path, key, choice):
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("CREATE TABLE IF NOT EXISTS slips "
                   "(id TEXT PRIMARY KEY NOT NULL, choice TEXT NOT NULL)")
        db.execute("INSERT INTO slips VALUES (?, ?) "
                   "ON CONFLICT(id) DO NOTHING", (key, choice))
        saved, = db.execute("SELECT choice FROM slips WHERE id=?",
                            (key,)).fetchone()
        if saved != choice:
            return "同号异稿，请核对"
        return f"已登记 {key} {saved}"

with TemporaryDirectory() as folder:
    path = Path(folder) / "desk.db"
    record(path, "R17", "fifth")
    print(record(path, "R17", "fifth"))
    print(record(path, "R17", "one"))
    with closing(sqlite3.connect(path)) as db:
        print(db.execute("SELECT * FROM slips").fetchall())
```

第一回故意不接返回值，模拟收好单子、丢了回信。第二回照抄。第三回拿旧号来登记另一个小节。你会看到下面三行。

```text
已登记 R17 fifth
同号异稿，请核对
[('R17', 'fifth')]
```

`DO NOTHING` 让撞上旧号的那次插入停手，原先存的候选还在。随后查出旧值逐字比对，第三回才有机会发现稿子变了。若把 `if` 和紧接着的退单那行删掉，第三回也会报“已登记”，显示的却是 `fifth`。

再看看 `record` 函数里 `with` 后面用逗号隔开的两项。这一行安排了写完以后怎样收尾，顺序恰好是反着来的。靠后的 `db` 负责在正常退出这段代码时提交已打开的事务，前面的 `closing` 随后把连接关掉。所以即便在里面写了 `return`，调用者拿到回执前仍要经过提交这一步。若提交时遇到错误，程序会报错，不能拿那句“已登记”当作凭据。

把第一回登记整行删掉再跑，模拟硬币的另一面。三行输出应当完全相同。再把第三回的号换成 `R18`，翻翻最后一行，这次簿子里就有两条了。

练习每次结束都会删掉临时目录，只验证了断开连接后重新办理这一步。真要经得住程序重启，检查点和登记簿都得放在重开后能读到的地方。还要约好留多久。收单人昨天已经清掉旧登记记录，递单人今天还在拿着旧号重试，那两张一模一样的修订单就又回来了。

## 参考资料 {#refs}

- Marc Brooker，[Timeouts, retries, and backoff with jitter](https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/)，Failures Happen 和 Retries and backoff 两节说明超时后副作用仍可能已发生，以及怎样限制重试次数、拉开间隔。文中的等待时长为自拟练习。
- Malcolm Featonby，[Making retries safe with idempotent APIs](https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/)，Reducing client complexity、Late arriving requests 和 Same client request ID, different intent 三节讨论按调用者和编号去重、原子写入、保留期限与同号不同参数。
- LangChain，[Persistence](https://docs.langchain.com/oss/python/langgraph/persistence)，开头对 Checkpointers 的说明及 MemorySaver does not persist between restarts 一节，解释检查点与仅保存在内存里的记录有何局限。
- SQLite，[UPSERT](https://www.sqlite.org/lang_upsert.html)，第 2 节 Description 中的唯一性冲突与 DO NOTHING。[SQLite is Transactional](https://www.sqlite.org/transactional.html) 说明事务的原子性。Python 文档 [How to use the connection context manager](https://docs.python.org/3/library/sqlite3.html#how-to-use-the-connection-context-manager) 说明事务提交、回滚和关闭连接的区别。
