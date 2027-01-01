- maturities.csv 来自 https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/debt/mspd/mspd_table_3_market?filter=record_date:eq:2026-11-30&page%5Bsize%5D=1000 。只计有到期日和 outstanding_amt 的明细，增发明细中留空的余额不再累计，按月汇总。monthly.csv 另含 FRED MTSR133FMS 和 MTSO133FMS，使用 2025-12 到 2026-11 按同月平移，百万换十亿。
- https://www.federalreserve.gov/releases/z1/current/html/F2_2_s.htm 及 https://www.federalreserve.gov/releases/z1/current/html/F3_2_s.htm 2026Q3。以持有端分摊财政部到期本金（市值和面值存在差异）。持仓缺失、不直接建模的央行与州政府按比例排除；信贷合作社计入银行。政府只含联邦，海外组为其余世界简化，企业承接未拆开的经常收入和税。
- FRED 序列链接为 https://fred.stlouisfed.org/series/ 后接代码。WDTGAL 12月23日财政账户，WRESBAL 12月23日当周准备金均值，PI、DSPI、PCE、A576RC1、A063RC1 为 2026年11月年率，除以12。TDSP 第三季度居民债务服务比例，BOPGSTB 10月贸易逆差，作为净进口付款代理。因统计边界差异，存款、银行储备和企业现金只能做各组支付能力近似。未做完整复式资产负债表，不建模存款创造、货币乘数与日内清算。
- 科技组依次为账面现金及等价物、经营现金流、购置设备等。后两项按报告期转月均。全球业务可能超出美国统计范围，不代表纯 AI 活动，完整经营现金流近似由其他企业净付，资本支出反向支付。工资及其他居民收入统一通过其他企业代付。
  - 微软 20.281 / 58 / 39.367，三个月 https://www.microsoft.com/en-us/investor/earnings/fy-2027-q1/press-release-webcast
  - Alphabet 56.334 / 127.149 / 131.953，九个月 https://www.sec.gov/Archives/edgar/data/1652044/000165204426000084/goog-20260930.htm
  - 亚马逊 55.783 / 42.422 / 77.259，三个月 https://ir.aboutamazon.com/news-release/news-release-details/2026/Amazon-com-Announces-Third-Quarter-Results/default.aspx
  - Meta 11.222 / 32.786 / 33.942，三个月 https://www.sec.gov/Archives/edgar/data/1326801/000162828026066773/meta-20260930.htm


本版 2025 家庭分布替代上一版单一居民账户，DEQ 取 SCF 调查加权值；具体宏观映射以 README.md 为准。美国财政部借款计划 https://home.treasury.gov/news/press-releases/sb0675 ，居民收支 https://www.bea.gov/news/2026/personal-income-and-outlays-november-2026 。
