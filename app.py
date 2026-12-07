"""
A 股财报看板 — MVP demo
运行：streamlit run app.py

依赖：streamlit、akshare、pandas、plotly
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go

st.set_page_config(page_title="A股财报看板", page_icon="📊", layout="wide")

st.title("📊 A 股财报看板")
st.caption("搜索公司名称（如 贵州茅台）或 6 位代码（如 600519），查看财报摘要与趋势")


@st.cache_data(show_spinner=False)
def load_codes():
    import os
    path = os.path.join(os.path.dirname(__file__), "a_codes.csv")
    df = pd.read_csv(path)
    df["code"] = df["code"].astype(str).str.zfill(6)
    return df


codes_df = load_codes()

query = st.text_input("搜索股票（名称或代码）", value="贵州茅台").strip()

if not query:
    st.info("输入公司名称或代码开始")
    st.stop()

if query.isdigit():
    matches = codes_df[codes_df["code"].str.startswith(query)]
else:
    matches = codes_df[codes_df["name"].astype(str).str.contains(query, na=False)]

if matches.empty:
    st.warning(f"没找到「{query}」，换个关键词试试（如「茅台」「银行」）")
    st.stop()

if len(matches) == 1:
    symbol = matches.iloc[0]["code"]
    st.success(f"找到：{matches.iloc[0]['name']}（{symbol}）")
else:
    options = matches.apply(lambda r: f"{r['name']}（{r['code']}）", axis=1).tolist()
    choice = st.selectbox(f"找到 {len(matches)} 个，选一个：", options)
    symbol = choice.split("（")[-1].rstrip("）")


# 常见股票名称表（行情接口容易被限流，demo 先用本地表）
NAME_MAP = {
    "600519": ("贵州茅台", "白酒"), "000858": ("五粮液", "白酒"), "600036": ("招商银行", "银行"),
    "000001": ("平安银行", "银行"), "601318": ("中国平安", "保险"), "600030": ("中信证券", "证券"),
    "300750": ("宁德时代", "电池"), "002594": ("比亚迪", "汽车"), "601012": ("隆基绿能", "光伏"),
    "600276": ("恒瑞医药", "医药"), "000333": ("美的集团", "家电"), "000651": ("格力电器", "家电"),
    "600887": ("伊利股份", "食品"), "601899": ("紫金矿业", "有色"), "600900": ("长江电力", "电力"),
    "601166": ("兴业银行", "银行"), "600009": ("上海机场", "机场"), "002415": ("海康威视", "安防"),
    "300059": ("东方财富", "证券"), "601888": ("中国中免", "免税"),
}


@st.cache_data(ttl=3600, show_spinner=False)
def load_basic_info(code: str):
    """公司基本信息（本地名称表，避免行情接口限流）"""
    name, industry = NAME_MAP.get(code, (code, "-"))
    return {"股票简称": name, "行业": industry}


@st.cache_data(ttl=3600, show_spinner=False)
def load_financial_abstract(code: str):
    """财务摘要：营收、净利润等（多报告期）"""
    import akshare as ak
    df = ak.stock_financial_abstract(symbol=code)
    return df


@st.cache_data(ttl=3600, show_spinner=False)
def load_indicators(code: str):
    """财务指标：ROE、毛利率等"""
    import akshare as ak
    df = ak.stock_financial_analysis_indicator(symbol=code, start_year="2020")
    return df


def fmt_num(x, unit="亿"):
    try:
        v = float(x)
        if pd.isna(v):
            return "-"
        return f"{v / 1e8:.2f} {unit}"
    except Exception:
        return str(x)


if not symbol.isdigit() or len(symbol) != 6:
    st.warning("请输入 6 位股票代码，例如 600519")
    st.stop()

col1, col2, col3 = st.columns(3)

# ---------- 基本信息 ----------
info = load_basic_info(symbol)
col1.metric("公司", info.get("股票简称", symbol))
col2.metric("行业", info.get("行业", "-"))
col3.metric("代码", symbol)

st.divider()

# ---------- 财务摘要 ----------
st.subheader("📈 财务摘要（按报告期）")
with st.spinner("加载财务数据…"):
    try:
        fin = load_financial_abstract(symbol)

        # akshare 的财务摘要列名：选项、指标、然后各报告期
        # 尝试整理成「指标 x 报告期」的表格
        if "指标" in fin.columns and "选项" in fin.columns:
            fin = fin.drop(columns=["选项"], errors="ignore")
            fin = fin.set_index("指标")
            # 只保留最近 8 个报告期
            fin = fin.iloc[:, :8]
            st.dataframe(fin, use_container_width=True, height=420)

            # 找营收、净利润行做图
            def find_row(keyword):
                for idx in fin.index:
                    if keyword in str(idx):
                        return idx
                return None

            rev_row = find_row("营业总收入") or find_row("营业收入")
            profit_row = find_row("归母净利润") or find_row("净利润")

            if rev_row or profit_row:
                periods = list(fin.columns)
                fig = go.Figure()
                if rev_row:
                    series = fin.loc[rev_row]
                    if isinstance(series, pd.DataFrame):
                        series = series.iloc[0]
                    vals = pd.to_numeric(series, errors="coerce")
                    fig.add_trace(go.Bar(name=str(rev_row), x=periods, y=vals))
                if profit_row:
                    series = fin.loc[profit_row]
                    if isinstance(series, pd.DataFrame):
                        series = series.iloc[0]
                    vals = pd.to_numeric(series, errors="coerce")
                    fig.add_trace(go.Bar(name=str(profit_row), x=periods, y=vals))
                fig.update_layout(
                    barmode="group",
                    title="营收 / 净利润趋势（元）",
                    xaxis_title="报告期",
                    yaxis_title="金额（元）",
                    legend=dict(orientation="h"),
                    xaxis_type="category",
                )
                st.plotly_chart(fig, use_container_width=True)
        else:
            st.dataframe(fin, use_container_width=True)
    except Exception as e:
        st.error(f"获取财务摘要失败：{e}")
        st.info("提示：akshare 接口可能临时变动，请升级 akshare（pip install -U akshare）后重试。")

st.divider()

# ---------- 财务指标 ----------
st.subheader("🧮 财务指标（ROE / 毛利率 / 净利率）")
with st.spinner("加载财务指标…"):
    try:
        ind = load_indicators(symbol)
        keep = [c for c in ind.columns if any(k in c for k in ["日期", "净资产收益率", "销售毛利率", "销售净利率", "资产负债率"])]
        if keep:
            ind = ind[keep]
        st.dataframe(ind.head(20), use_container_width=True, height=360)
    except Exception as e:
        st.warning(f"获取财务指标失败：{e}")

st.divider()
st.caption("数据来源：akshare（公开数据）· 仅供学习研究，不构成投资建议")
