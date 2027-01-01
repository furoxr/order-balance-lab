# Order Balance Lab

用**买单、卖单、账户余额**模拟经济系统。订单记录数量、限价、交易对手和时间。模型让个体在有限信息下成交，再检查付款缺口、分配结果和资源消耗。

A collection of reproducible economic simulations built around orders, deadlines and account balances.

## 统一经济模拟引擎

新实验使用 [engine](engine/)，只依赖 Python 3.9+ 标准库。参与者能下买单、下卖单、查余额。商品、劳动、原料、现金和债券都是分账户余额。交付、应收应付、持仓变化和付款排队由引擎记录。

```sh
python3 -m engine demo
python3 -m engine households --paths 5
python3 -m engine policy --paths 5
python3 -m engine backtest
```

每次运行会打印独立的输出目录。用 `python3 -m engine replay --snapshot 目录/snapshot.json` 回放示例或代表性路径。五项基础工作的实现、设计来源与假设见[引擎说明](docs/engine.md)。

```python
from engine import Engine

w = Engine({'厂': {'电': 2}, '家': {'cash': 15}},
           recipes={'商品': {'电': 1}}, credit=[['厂', '家', 20]])
w.agent('厂').sell('商品', 2, 10, make=True, terms=(2,))
w.agent('家').buy('商品', 2, 10, consume=True, terms=(2,))
w.run(2)
assert w.agent('厂').balance().receivable == 5
assert w.agent('家').balance().overdue == 5
```

**验证边界**　新版家庭与政策场景复用了既有 40 组家庭数据，先实现单月配对试验。旧版 12 组实验保留为独立基准。历史消费和偿债率回测没有同时胜过简单基准，见[验证结果](docs/validation.md)。旧版政策阈值、AI 替代临界点和危机日期不能据此视为已经验证的现实预测。

## 2008 年次贷危机实验

[结果与复算](docs/subprime/) · [数据来源和假设](docs/subprime/method.md) · [逐月表](docs/subprime/monthly.csv)

从 2005 年贷款特征与商业银行现金比例出发，跟踪 2006–2010 年的工资、消费、按揭、售房、银行间清算和隔夜票据。只将上月短端利率作为后续外生时序。每月模拟一个起始融资日和五个连续观察日。

```sh
python3 -m engine.crisis --paths 10 --controls 2 --workers 2
python3 -m engine.crisis
```

第一条用于快速检查。第二条运行 10,000 条主路径，五种对照各 1,000 条。分期引擎按种子复算，旧版 paths 保留独立回归。

## 旧版实验与回归

```sh
python3 -m unittest discover -s tests -v
python3 regress.py                 # 重新计算全部 12 个实验并比较 13 张表
python3 regress.py lock households # 也可单独选择
```

旧版实验需要 Python 3.9+、C++17 编译器和 POSIX shell。金融与家庭模块另需 Node.js 18+。不需要下载依赖或登录外部服务。

```sh
git clone https://github.com/furoxr/order-balance-lab.git
cd order-balance-lab
python3 lab.py resources --quick
```

快速运行让六种机制分别走 20 条百年路径，输出 paths.csv 和 years.csv。完整运行会生成离线交互报告。

```sh
python3 lab.py resources
python3 lab.py --help
```

结果写入 runs 下的新目录。重复运行保留旧结果，终端会打印本次输出路径。部分完整实验会并行启动多个进程并写出数百 MB 中间数据。

## 示例：没有货币也能分配稀缺商品吗？

[资源模型](models/resources/)允许 40 组家庭在相同的 100 年需求与供给冲击下申请六类产品。生产同时扣减电力、耕地、铜、计算与机器工时。每种机制使用同一组 10,000 条路径。

| 分配规则 | 总需求满足率 | 基本需求满足率 |
|---|---:|---:|
| 固定货币与等额分红 | 78.02% | 99.33% |
| 可累积额度 | 78.02% | 99.33% |
| 到期清零额度 | 77.98% | 99.38% |
| 免费按申请顺序 | 70.05% | 69.80% |
| 基本品免费、其余竞价 | 77.61% | 99.31% |
| 无货币、基本品优先按比例 | 78.00% | 99.31% |

以上是如实申报的基准场景。改变需求申报、优先级或铜回收率，结果也会改变。[全部情景汇总](examples/resources-summary.csv) · [配对比较](examples/resources-paired.csv) · [生产配方](models/resources/inputs.csv)

## 实验目录

每个目录是一套独立的模型快照，运行时将目录名传给 lab.py。跨模块比较前请先核对期限、阈值和归集层级。

| 模块 | 研究问题 |
|---|---|
| [resources](models/resources/) | 五种物理约束下，六种分配规则如何影响短缺与超领？ |
| [century](models/century/) | 工资归零后的一百年，股权交易和分红如何影响消费？ |
| [policy](models/policy/) | 不同收入回流途径能否同时维持消费、偿债、企业经营与财政支付？ |
| [households](models/households/) | 家庭分组和市场撮合如何影响劳动替代压力？ |
| [labor](models/labor/) | 工资订单缩减如何传导到消费和企业回款？ |
| [lock](models/lock/) | 成交和融资机会到期如何改变跨期履约能力？ |
| [local](models/local/) | 去掉全局协调后，有限的撮合时间会带来多少欠付？ |
| [adjust](models/adjust/) | 取消一笔订单后，恢复履约至少要调整多少其他订单？ |
| [critical](models/critical/) | 哪些融资订单不能被替代？ |
| [space](models/space/) | 未来可行交易空间有多大，收缩速度能否预警？ |
| [seven](models/seven/) | 七部门能否在给定额度内同时履约？ |
| [paths](models/paths/) | 从模拟的 2008 年初账本出发，隔夜融资何时出现冻结？该模块输出 CSV。 |

## 数据与复现边界

- 数据来源、参数和复算说明见各目录的 README 与 sources.md。家庭输入来自[美联储公开 SCF](https://www.federalreserve.gov/econres/scfindex.htm)的 40 组加权汇总。仓库不包含逐户原始记录。
- 公开资料用于确定起点和部分数量级。未来订单、行为参数、生产配方和政策选择是实验假设。模拟频率不能解释为现实事件的发生概率。
- 同一批种子用于配对比较。仅计算代码与统计输出反映重新运行后的参数；部分 HTML 解读文字沿用参考运行。修改假设后请以重新生成的表格为准。
- [examples](examples/) 存放小型参考结果。完整路径、临时文件和生成报告不纳入版本控制。
