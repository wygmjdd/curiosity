# 第一季，弄明白隐藏层究竟帮了什么忙

从手写数字 3 的两个像素出发，算出网络为什么把它识别为 8，再确定第一个权重的调整方向。读完这一季，读者应能用四张纸片解释单个线性分类器的局限、隐藏层和非线性激活函数的作用，并亲手更新小网络的九个参数。

## 神经网络的两道题

第一道题一直用同一张照片。两个格子是 0.8、0.4，隐藏层报 1、0。3 得 1 分，8 得 2 分。给 3 的概率约 0.2689，交叉熵约 1.3133。最先乘以 0.8 的那个权重，梯度约 1.75454。假如将这组数换掉，前向、损失和反向三篇都得跟着重算。这个例子用手填的参数说明怎么算。

另一道题从只涂一格的纸片长出来。让程序从四个黑白组合里学习异或，最后抢在看结果前先猜一猜，上下各涂半格，它会怎么答？两次训练都能通过四张纸片的检查，对第五张却给出不同分数。这里用一半平方差，最后一个数只作打分。异或在灰色输入上的含义得另行约定。

| 专题篇序 | 稿源 | 读到这里可以做的事 |
| --- | --- | --- |
| 1 | [神经网络究竟是如何工作的？](../manuscripts/network/index.md) | 在知识地图上找到自己卡住的地方，说清一次认字和一次学习各需要什么。 |
| 2 | [输入层](../manuscripts/pixels/index.md) | 把 25 个数重新画成 3，试试仅保留墨水总量会漏掉什么。 |
| 3 | [一个神经元](../manuscripts/neuron/index.md) | 挪动及格线，再换算成偏置，检查权重同记数单位的关系。 |
| 4 | [隐藏层和激活函数](../manuscripts/hidden/index.md) | 从四张纸片找出单个线性打分器的矛盾，验算两种带 ReLU 的解。 |
| 5 | [前向传播与输出层](../manuscripts/forward/index.md) | 算出给 3 的概率，再试试所有分数一起加一百、一齐乘以四。 |
| 6 | [损失函数](../manuscripts/loss/index.md) | 给两份同是八十分的答卷算出不同的平均交叉熵。 |
| 7 | [重庆小面与梯度下降](../manuscripts/descent/index.md) | 在秤上从 130 克出发，试出哪些步子会越走越远。 |
| 8 | [反向传播](../manuscripts/backward/index.md) | 由两条路径算回第一个权重，再拿中心差分核对。 |
| 9 | [亲手训练](../manuscripts/training/index.md) | 用 Python 算一千次更新，手算第一步，并给两个模型各出一道灰色的题。 |

## 第十篇，隐藏层与泛化

[《第三次尝试理解“神经网络”》](../manuscripts/generalization/index.md)回应两篇公开笔记提出的问题。用四张纸片解释隐藏层怎样改变输入的表示，再比较两个网络对半灰纸片的预测。结合白天拍摄蝙蝠的假设，说明训练样本上答对的模型为何可能依赖背景线索。区分复现一次计算、解释模型学到的特征和检验泛化能力。问题来源见 2024 年的[初次尝试](https://biyego.com/docs/2024/11/2024-11-10-yue-du-shu-mu-chu-ci-chang-shi-li-jie-shen-jing/)和 2026 年的[再次尝试](https://biyego.com/posts/2026/zai-ci-chang-shi-li-jie-shen-jing-c1fc73505d38/)。

## 神经网络第二季，位置变了，答案该不该变？

把手写的 8 向右挪一格，还应该读成 8。把借条上的两个人名对调，该还书的人却变了。读完这两组题，能指出哪些位置信息被保留、哪些被丢掉，再设计一道能把两种规则区分开的测试题。

| 专题篇序 | 读到这里可以做的事 |
| --- | --- |
| 1～6 | 把[错位的笔画](../manuscripts/images/index.md)放进小方格，算卷积、填充、池化和感受野，在[不同通道](../manuscripts/channels/index.md)找回同一位置的响应。 |
| 7～11 | 转动一张 [6 的图片](../manuscripts/augmentation/index.md)，判断标签能否沿用。按书写者留出测试集，数漏认和误认，选复核门槛，检查[九成把握](../manuscripts/calibration/index.md)是否可信。 |
| 12～14 | 交换[借条](../manuscripts/language/index.md)上的人名，用共现次数给动词画出方向，最后手算[“还”字怎样读到邻字](../manuscripts/attention/index.md)。 |

## 穿插着读

首批按候选次序排了十五篇。第一周的主线读到隐藏层。中间穿插[听完书为什么想不起书名](../manuscripts/recall/index.md)和[隔多久再读一遍](../manuscripts/spacing/index.md)，到周日去看[海底的鲸骨](../manuscripts/whale/index.md)。第二周从前向传播走到反向传播，中间试试[合上书来写读书笔记](../manuscripts/testing/index.md)，再将[举一反三](../manuscripts/transfer/index.md)带回那张鸟与蝙蝠的照片。周日抬头看看[傍晚的红天](../manuscripts/sky/index.md)。第十五篇亲手训练，留给下一回连着读主线的日子。

这是从周一开始、每天读一篇的试读建议。核准稿可以同批上线。选下一批时，先记下读完这一篇还说不清楚的那件事，再看它能不能接上下一篇。

记忆第 5～19 篇从[报出旧地址](../manuscripts/forgetting/index.md)讲到记忆的组织和提取，沿着[词表里没有的词](../manuscripts/lure/index.md)追查记忆偏差，再试试怎样[记得去还书](../manuscripts/prospective/index.md)，最后给[梦里的往事](../manuscripts/dreams/index.md)找日期。

好奇心漫游第 3～17 篇可以从[白天的月亮](../manuscripts/moonlight/index.md)、[海里的盐](../manuscripts/seasalt/index.md)、[山谷的回声](../manuscripts/echo/index.md)、[辣味](../manuscripts/chili/index.md)和[赶路的里程](../manuscripts/roads/index.md)里任选一篇读起。

## Agent 开发第一季，谁来判断一条链接改对了？

读者点不开“第五张纸片”。用这张虚构的报错单，搭一套能查目录、交候选修订、留下证据的程序。教学目录 v7 只取[训练篇](../manuscripts/training/index.md)的 one 和 fifth 两节，旧地址中的 gray 是练习设定。后续目录变更也只在示例里发生。

| 专题篇序 | 读到这里可以做的事 |
| --- | --- |
| 1～2 | 从[总览](../manuscripts/agents/index.md)拆出需要模型判断的步骤，在[执行循环](../manuscripts/agent-loop/index.md)里复现重复查询。 |
| 3～6 | 给 [Harness](../manuscripts/harness/index.md) 做交叉试验，检查[工具契约](../manuscripts/tool-contract/index.md)，分配[上下文预算](../manuscripts/context-budget/index.md)，从[检查点](../manuscripts/checkpoint/index.md)恢复。 |
| 7～10 | 画出 [MCP 的两条连接](../manuscripts/mcp/index.md)，读懂[初始化](../manuscripts/mcp-init/index.md)与[工具调用](../manuscripts/mcp-tools/index.md)，在[两个本地进程](../manuscripts/mcp-stdio/index.md)之间收发七条报文。 |
| 11～13 | 决定何时用[多个 Agent](../manuscripts/multi-agent/index.md)，区分[委派和移交](../manuscripts/handoff/index.md)，计算[并行](../manuscripts/parallel/index.md)耗时并合并结果。 |
| 14～15 | 用[六道题](../manuscripts/agent-evals/index.md)找出总分相同的两个版本各错在哪里，最后[回放修订单](../manuscripts/agent-lab/index.md)，检验目录变化和误收。 |

## 灵魂与意识第一季，旁人怎么知道我经历了什么？

标题标明每篇的读法。【故事】追问谁在讲、哪些细节有记录可查、哪些说法还未经证实。【科学】读实验方法和数据，留意没测到什么。

| 专题篇序 | 读到这里可以做的事 |
| --- | --- |
| 1 | 从[忘了内容的梦](../manuscripts/consciousness/index.md)开始，给“没做梦”和“知道做过梦”各留一格。 |
| 2～8 | 从[庄周梦蝶](../manuscripts/butterfly-dream/index.md)读到[伊南娜下冥界](../manuscripts/innana/index.md)，找出谁还记得离开身体之后的事。 |
| 9～10 | 对照[《外星人访谈录》](../manuscripts/alien-interview/index.md)的编者声明和书中来信，再查[“灵魂重 21 克”](../manuscripts/soul-weight/index.md)用了哪一次读数。 |
| 11～18 | 沿[手指的触觉通路](../manuscripts/neural-signal/index.md)找信号，画出自己的盲点，比较[橡胶手实验](../manuscripts/rubber-hand/index.md)里尺子能量的和问卷要问的。 |
| 19～22 | 给[梦里做算术的人](../manuscripts/dream-dialogue/index.md)判分，查看[濒死体验研究](../manuscripts/near-death/index.md)到底问了谁，比较[两种意识理论](../manuscripts/conscious-theories/index.md)事先做出的预测。 |
| 23～24 | 读[达尔文的早餐问卷](../manuscripts/breakfast-table/index.md)，分清画面有多亮和细节有多清楚，再看[瞳孔的变化](../manuscripts/mind-eye/index.md)能帮忙回答哪一问。 |
| 25～26 | 把[海伦·凯勒的回忆](../manuscripts/keller-water/index.md)和老师的信对着读，再查[辨认盲文的实验](../manuscripts/braille/index.md)里谁做了脑扫描，谁做了磁刺激。 |
| 27～28 | 从[庞加莱登上马车](../manuscripts/poincare/index.md)读到[小睡后的数字题](../manuscripts/sleep-insight/index.md)，分清想通、验证和第一次用上窍门的时刻。 |
| 29～30 | 算一算[自己挠痒时](../manuscripts/self-tickle/index.md)泡沫迟到两百毫秒占一个来回的几分之几，再对齐[弯手指前的两份记录](../manuscripts/will-clock/index.md)，分清准备动作和拿定主意。 |
