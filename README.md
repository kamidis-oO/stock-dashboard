# A 股财报看板

用 Streamlit + akshare 做的 A 股财报查看工具。
搜索公司名称或代码，查看财务摘要、营收/净利润趋势、ROE/毛利率等指标。

## 功能

- 按公司名称搜索（内置 5582 只 A 股代码表）
- 财务摘要（营收、净利润、现金流、每股收益）
- 营收/净利润柱状图
- 财务指标（ROE、毛利率、净利率、资产负债率）

## 本地运行

```bash
pip install -r requirements.txt
streamlit run app.py
```

## 数据源

akshare（公开数据，免费）· 仅供学习研究，不构成投资建议