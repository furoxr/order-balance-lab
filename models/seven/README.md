# 七部门月度结算实验

2026-12-30 信息截面，2027-01 至 2028-12。金额单位十亿美元。打开 index.html 可离线查阅。Node.js 18+、Python 3.9+ 无依赖，按顺序运行 node model.cjs、node sensitivity.cjs、python3 check.py、python3 report.py。会覆盖计算结果，报告解读文字对应原始版本。仅 model.cjs 默认 10000 为正式结果。模型参数和输入常量在 model.cjs 前 90 行。固定种子逐路径复现。

## 数据
- maturities.csv 来自 https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/debt/mspd/mspd_table_3_market?filter=record_date:eq:2026-11-30&page%5Bsize%5D=1000 。只计有到期日和 outstanding_amt 的明细，增发明细中留空的余额不再累计，按月汇总。monthly.csv 另含 FRED MTSR133FMS 和 MTSO133FMS，使用 2025-12 到 2026-11 按同月平移，百万换十亿。
- https://www.federalreserve.gov/releases/z1/current/html/F2_2_s.htm 及 https://www.federalreserve.gov/releases/z1/current/html/F3_2_s.htm 2026Q3。以持有端分摊财政部到期本金（市值和面值存在差异）。持仓缺失、不直接建模的央行与州政府按比例排除；信贷合作社计入银行。政府只含联邦，海外组为其余世界简化，企业承接未拆开的经常收入和税。
- FRED 序列链接为 https://fred.stlouisfed.org/series/ 后接代码。WDTGAL 12月23日财政账户，WRESBAL 12月23日当周准备金均值，PI、DSPI、PCE、A576RC1、A063RC1 为 2026年11月年率，除以12。TDSP 第三季度居民债务服务比例，BOPGSTB 10月贸易逆差，作为净进口付款代理。因统计边界差异，存款、银行储备和企业现金只能做各组支付能力近似。未做完整复式资产负债表，不建模存款创造、货币乘数与日内清算。
- 科技组依次为账面现金及等价物、经营现金流、购置设备等。后两项按报告期转月均。全球业务可能超出美国统计范围，不代表纯 AI 活动，完整经营现金流近似由其他企业净付，资本支出反向支付。工资及其他居民收入统一通过其他企业代付。
  - 微软 20.281 / 58 / 39.367，三个月 https://www.microsoft.com/en-us/investor/earnings/fy-2027-q1/press-release-webcast
  - Alphabet 56.334 / 127.149 / 131.953，九个月 https://www.sec.gov/Archives/edgar/data/1652044/000165204426000084/goog-20260930.htm
  - 亚马逊 55.783 / 42.422 / 77.259，三个月 https://ir.aboutamazon.com/news-release/news-release-details/2026/Amazon-com-Announces-Third-Quarter-Results/default.aspx
  - Meta 11.222 / 32.786 / 33.942，三个月 https://www.sec.gov/Archives/edgar/data/1326801/000162828026066773/meta-20260930.htm

## 假设和可行性
每月各部门以买卖订单、约定的未来收付款和余额记账。ledger.csv 是零扰动路径。fixed 为路径中已承诺的付款，optional 为本月可成交上限而非实付。月末同月净额结算。金融交易以现金换未来债权，新增融资基准简化为零息、窗口外归还本金。没有考察 2029 年及以后能否还清。roll 为额外每季滚动三成到期本金的压力情景。财政支出按 65/21/14 分摊，家庭偿债按 60/40 分给银行及非银，新增贷款以偿债额 85% 为锚。上述占比为假设。净发债前3个月每月 800/3，其他月份 150，第二年重复。来源 https://home.treasury.gov/news/press-releases/sb0675/ 只支持 2027 年第一季度总量。买方认购上限以到期本金加净计划的 106% 为中心。其余 17 条授信边和额度均为情景设置，未取得真实双边订单。行为冲击是三个独立均匀分布中心化后求和，缩放至单位方差，逐月自相关系数 0.82，相关性来自共同冲击。历史未校准。

每个月七个节点，上月到下月的余额结转无限制。起点余额和固定净流入为源边，固定净流出为汇边，可成交融资为有向限额边。每月累加扩展网络并求最大流，汇边全部可饱和等价于存在同时履约方案。最小累计外援是汇边需求减最大流，允许外援直接补到缺口端。用残量网络重排以前的融资，给出乐观上界，非实际逐月锁定策略。把某一个部门在起点的可用资金上调到远超全部需求并重算，七次都不能清零且最低外援至少100时计为 multi。这是自定压力标准，并不表示所有部门逐一违约。check.py 对 cases.json 55条路径独立枚举每月128种割集并做动态规划复核。

paths.csv 月份从1开始，0表示未出现。first 首次无解，cut 该月最小割汇侧，shortfall 首次缺口，large2 连续两月新增缺口均至少50，warning 首次预警，projected 该次预计无解月，deficit12/24 最低累计外援，multi 跨部门标准。仅 base 路径计算预警，其他行预警字段不适用。预警只用当月及以前冲击做条件均值外推，不读未来随机数，允许重排历史融资。summary.csv 及 sensitivity.csv 为路径数，timing.csv 为四项敏感性按月首次触发数。图表为窗口内模拟，不构成危机日期或现实概率估计。
