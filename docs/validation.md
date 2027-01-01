# 验证记录

## 12 个旧实验

基准源为 [37a9ab2](https://github.com/furoxr/order-balance-lab/tree/37a9ab2f460e48122974636ed8fa201c42d420c0) 和对应历史输出。冻结文件来自 examples 和 tests/golden，见[摘要清单](../tests/golden/SHA256SUMS)。旧实验继续使用各自原始算法。唯一的启动修复是在 policy 生成报告前运行已有的 combo.sh 和 extra.sh，避免依赖上次留下的 CSV。

完整运行核对 13 张表，共 491 行数据。逐行逐列比较，文本按原值，数值相对容差 1e-9、绝对容差 1e-8。行数不含标题。

| 实验 | 参照表 | 行数 |
|---|---|---:|
| adjust | metrics | 48 |
| century | summary | 26 |
| critical | metrics | 48 |
| households | results | 150 |
| labor | summary | 34 |
| local | scenarios | 14 |
| lock | scenarios | 5 |
| paths | windows | 20 |
| policy | thresholds | 45 |
| resources | summary、paired | 54 + 20 |
| seven | summary | 6 |
| space | metrics | 21 |

`python3 regress.py` 重新计算。也可运行 `FULL_REGRESSION=1 python3 -m unittest discover -s tests -v`。默认测试核对冻结文件完整性、引擎行为、回测时点、配对条件和旧框架的轻量测试。回归通过说明旧数值可以复现，无法证明旧模型结论真实或新场景与之等价。

## 美国季度滚动回测

[数据快照](../data/us.csv)来自 FRED，使用 BEA 的[名义个人消费支出](https://fred.stlouisfed.org/series/PCE)和[可支配个人收入](https://fred.stlouisfed.org/series/DSPI)，以及美联储的[家庭偿债负担率](https://fred.stlouisfed.org/series/TDSP)。前两项取季度内三个月经季调年率均值，单位十亿美元。后者取季度应付债务服务与可支配收入的百分比，衡量应付负担，不能当作违约率。

取 2005Q1 到 2025Q4 的 84 季，保留原始下载版本中的修订值。将三个序列下载为 observation_date 开头的 CSV 后，可用 `python3 data/build.py PCE.csv DSPI.csv TDSP.csv rebuilt.csv` 重建。日后修订会造成差异。固定假设滞后一季可见，没有使用每个历史发布日的数据版本。

对 2010Q1 至 2025Q4 的每个目标季度 t，在 t−1 季末用截至 t−2 的 16 个季度滚动校准。以历史收入环比中位数外推两季，用最近四季消费收入比、偿债率的中位数生成订单。年率乘 250 转为季度百万美元整数，收入到账、应付账款清算后，按可用现金购买消费品。每期单独初始化。基准一保持末值，基准二把过去四季的变化线性外推两季。未来值只用于评分，测试另有扰动未来数据的检查。

| 平均绝对误差 | 订单场景 | 末值持平 | 线性趋势 |
|---|---:|---:|---:|
| 消费支出，十亿美元年率 | 243.87 | 398.53 | **200.88** |
| 偿债负担率，百分点 | 0.407 | **0.298** | 0.306 |

[逐季输出](predictions.csv)和[完整误差](scores.csv)由 `python3 -m engine backtest` 生成。额外[现金缓冲对照](buffers.csv)只改变期初现金占季度收入的比例。默认 12.5% 和 6.25% 都没有限制购买，零缓冲下 57 个季度出现缩量，消费平均绝对误差增至 483.78。此对照在查看初步结果后增加，属于探索性分析。

这只是单一家庭部门的历史滚动检验。默认结果主要反映收入和订单需求估计。偿债率由历史负担生成，不能验证微观信用网络、政策效果、金融危机时点或自动化临界值。
