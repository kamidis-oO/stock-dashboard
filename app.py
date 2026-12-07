"""
A 股财报看板 v2
- 语言切换（中文 / English）
- 按名称或代码搜索
- 财报摘要 + 营收/净利润图
- 财务指标（ROE / 毛利率 / 净利率）
- 估值（PE / PB）
- 两家公司对比
- 自选股（当前会话）
- 导出 CSV

运行：streamlit run app.py
"""

import os

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="A-Share Dashboard", page_icon="📊", layout="wide")

# ---------------- i18n ----------------
T = {
    "中文": {
        "lang_label": "语言 / Language",
        "title": "📊 A 股财报看板",
        "caption": "搜索公司名称（如 贵州茅台）或 6 位代码（如 600519）",
        "search": "搜索股票（名称或代码）",
        "found": "找到",
        "notfound": "没找到",
        "try": "换个关键词试试（如「茅台」「银行」）",
        "empty": "输入公司名称或代码开始",
        "choose": "找到 {n} 个，选一个：",
        "company": "公司",
        "industry": "行业",
        "code": "代码",
        "tab_report": "单只财报",
        "tab_compare": "对比",
        "tab_watch": "自选股",
        "abstract": "📈 财务摘要（按报告期）",
        "chart": "营收 / 净利润趋势（元）",
        "indicators": "🧮 财务指标（ROE / 毛利率 / 净利率）",
        "valuation": "💰 估值",
        "pe": "市盈率 PE(TTM)",
        "pb": "市净率 PB",
        "pe_chart": "PE 走势（近一年）",
        "period": "报告期",
        "amount": "金额（元）",
        "rev": "营业总收入",
        "profit": "归母净利润",
        "disclaimer": "数据来源：akshare（公开数据）· 仅供学习研究，不构成投资建议",
        "export": "⬇️ 导出 CSV",
        "pick_a": "公司 A",
        "pick_b": "公司 B",
        "compare_table": "📊 关键指标对比",
        "add_watch": "加到自选",
        "watch_list": "自选股列表",
        "watch_empty": "自选股是空的，搜索一只加进来。",
        "watch_limit": "免费版最多 5 只（Pro 无限制）",
        "remove": "删除",
        "pro": "⭐ Pro 版（规划中）：无限制对比、自选股、导出 PDF、邮件提醒",
        "no_data": "没有数据",
        "metric": "指标",
        "value": "值",
    },
    "English": {
        "lang_label": "Language / 语言",
        "title": "📊 A-Share Financial Dashboard",
        "caption": "Search by company name (e.g. 贵州茅台) or 6-digit code (e.g. 600519)",
        "search": "Search stock (name or code)",
        "found": "Found",
        "notfound": "Not found",
        "try": "Try another keyword (e.g. 茅台, bank)",
        "empty": "Type a company name or code to start",
        "choose": "{n} matches, pick one:",
        "company": "Company",
        "industry": "Industry",
        "code": "Code",
        "tab_report": "Report",
        "tab_compare": "Compare",
        "tab_watch": "Watchlist",
        "abstract": "📈 Financial Summary",
        "chart": "Revenue / Net Profit Trend (CNY)",
        "indicators": "🧮 Key Ratios (ROE / Gross Margin / Net Margin)",
        "valuation": "💰 Valuation",
        "pe": "P/E (TTM)",
        "pb": "P/B",
        "pe_chart": "P/E Trend (last year)",
        "period": "Period",
        "amount": "Amount (CNY)",
        "rev": "Total Revenue",
        "profit": "Net Profit (attributable)",
        "disclaimer": "Source: akshare (public data) · For research only, not investment advice",
        "export": "⬇️ Export CSV",
        "pick_a": "Company A",
        "pick_b": "Company B",
        "compare_table": "📊 Key Metrics Comparison",
        "add_watch": "Add to watchlist",
        "watch_list": "Watchlist",
        "watch_empty": "Watchlist is empty. Search a stock and add it.",
        "watch_limit": "Free plan: max 5 stocks (Pro: unlimited)",
        "remove": "Remove",
        "pro": "⭐ Pro (planned): unlimited compare, watchlist, PDF export, email alerts",
        "no_data": "No data",
        "metric": "Metric",
        "value": "Value",
    },
}

with st.sidebar:
    lang = st.radio("Language / 语言", ["中文", "English"], index=0)
t = T[lang]

# ---------------- data ----------------
@st.cache_data(show_spinner=False)
def load_codes():
    path = os.path.join(os.path.dirname(__file__), "a_codes.csv")
    df = pd.read_csv(path)
    df["code"] = df["code"].astype(str).str.zfill(6)
    return df


@st.cache_data(ttl=3600, show_spinner=False)
def load_financial(code: str):
    import akshare as ak
    return ak.stock_financial_abstract(symbol=code)


@st.cache_data(ttl=3600, show_spinner=False)
def load_indicators(code: str):
    import akshare as ak
    return ak.stock_financial_analysis_indicator(symbol=code, start_year="2020")


@st.cache_data(ttl=3600, show_spinner=False)
def load_valuation(code: str, indicator: str):
    import akshare as ak
    return ak.stock_zh_valuation_baidu(symbol=code, indicator=indicator, period="近一年")


NAME_MAP = {
    "600519": ("贵州茅台", "白酒"), "000858": ("五粮液", "白酒"), "600036": ("招商银行", "银行"),
    "000001": ("平安银行", "银行"), "601318": ("中国平安", "保险"), "600030": ("中信证券", "证券"),
    "300750": ("宁德时代", "电池"), "002594": ("比亚迪", "汽车"), "601012": ("隆基绿能", "光伏"),
    "600276": ("恒瑞医药", "医药"), "000333": ("美的集团", "家电"), "000651": ("格力电器", "家电"),
    "600887": ("伊利股份", "食品"), "601899": ("紫金矿业", "有色"), "600900": ("长江电力", "电力"),
}

codes_df = load_codes()


def lookup(query: str):
    query = (query or "").strip()
    if not query:
        return None
    if query.isdigit():
        m = codes_df[codes_df["code"].str.startswith(query)]
    else:
        m = codes_df[codes_df["name"].astype(str).str.contains(query, na=False)]
    if m.empty:
        return None
    row = m.iloc[0]
    return row["code"], row["name"]


def pick_stock(label: str, default: str = "贵州茅台"):
    q = st.text_input(label, value=default, key=f"q_{label}")
    if not q.strip():
        st.info(t["empty"])
        return None
    res = lookup(q)
    if res is None:
        st.warning(f"{t['notfound']}「{q}」· {t['try']}")
        return None
    code, name = res
    st.success(f"{t['found']}：{name}（{code}）")
    return code, name


def get_fin_table(code: str):
    fin = load_financial(code)
    if "指标" not in fin.columns:
        return None
    fin = fin.drop(columns=["选项"], errors="ignore").set_index("指标")
    return fin.iloc[:, :8]


def row_of(fin, keyword):
    for idx in fin.index:
        if keyword in str(idx):
            return idx
    return None


def bar_chart(fin, title):
    periods = list(fin.columns)
    fig = go.Figure()
    rev = row_of(fin, "营业总收入") or row_of(fin, "营业收入")
    profit = row_of(fin, "归母净利润") or row_of(fin, "净利润")
    for row, name in [(rev, "Revenue / 营收"), (profit, "Net profit / 净利润")]:
        if row:
            series = fin.loc[row]
            if isinstance(series, pd.DataFrame):
                series = series.iloc[0]
            fig.add_trace(go.Bar(name=name, x=periods, y=pd.to_numeric(series, errors="coerce")))
    fig.update_layout(barmode="group", title=title, xaxis_title=t["period"],
                      yaxis_title=t["amount"], legend=dict(orientation="h"), xaxis_type="category")
    return fig


def valuation_block(code: str):
    try:
        pe_df = load_valuation(code, "市盈率(TTM)")
        pb_df = load_valuation(code, "市净率")
        pe = pe_df["value"].iloc[-1] if not pe_df.empty else None
        pb = pb_df["value"].iloc[-1] if not pb_df.empty else None
        c1, c2 = st.columns(2)
        c1.metric(t["pe"], f"{pe:.2f}" if pe is not None else "-")
        c2.metric(t["pb"], f"{pb:.2f}" if pb is not None else "-")
        if pe_df is not None and not pe_df.empty:
            fig = go.Figure()
            fig.add_trace(go.Scatter(x=pe_df["date"], y=pe_df["value"], mode="lines", name="PE(TTM)"))
            fig.update_layout(title=t["pe_chart"], xaxis_title="", yaxis_title="PE", height=320)
            st.plotly_chart(fig, use_container_width=True)
    except Exception as e:
        st.warning(f"{t['no_data']}: {e}")


# ---------------- UI ----------------
st.title(t["title"])
st.caption(t["caption"])
st.sidebar.caption(t["pro"])

tab_report, tab_compare, tab_watch = st.tabs([t["tab_report"], t["tab_compare"], t["tab_watch"]])

# ---- Tab 1: single report ----
with tab_report:
    picked = pick_stock(t["search"])
    if picked:
        code, name = picked
        info = NAME_MAP.get(code, (name, "-"))
        c1, c2, c3 = st.columns(3)
        c1.metric(t["company"], info[0])
        c2.metric(t["industry"], info[1])
        c3.metric(t["code"], code)

        st.divider()
        st.subheader(t["valuation"])
        valuation_block(code)

        st.divider()
        st.subheader(t["abstract"])
        try:
            fin = get_fin_table(code)
            if fin is not None:
                st.dataframe(fin, use_container_width=True, height=380)
                st.plotly_chart(bar_chart(fin, t["chart"]), use_container_width=True)
                csv = fin.reset_index().to_csv(index=False).encode("utf-8-sig")
                st.download_button(t["export"], data=csv, file_name=f"{code}_financial.csv", mime="text/csv")
            else:
                st.warning(t["no_data"])
        except Exception as e:
            st.error(f"{t['no_data']}: {e}")

        st.divider()
        st.subheader(t["indicators"])
        try:
            ind = load_indicators(code)
            keep = [c for c in ind.columns if any(k in c for k in ["日期", "净资产收益率", "销售毛利率", "销售净利率", "资产负债率"])]
            if keep:
                ind = ind[keep]
            st.dataframe(ind.head(20), use_container_width=True, height=360)
        except Exception as e:
            st.warning(f"{t['no_data']}: {e}")

# ---- Tab 2: compare ----
with tab_compare:
    col_a, col_b = st.columns(2)
    with col_a:
        a = pick_stock(t["pick_a"], "贵州茅台")
    with col_b:
        b = pick_stock(t["pick_b"], "宁德时代")

    if a and b:
        try:
            fin_a, fin_b = get_fin_table(a[0]), get_fin_table(b[0])
            rows = []

            def latest(fin, keyword):
                row = row_of(fin, keyword)
                if not row:
                    return None
                series = fin.loc[row]
                if isinstance(series, pd.DataFrame):
                    series = series.iloc[0]
                vals = pd.to_numeric(series, errors="coerce").dropna()
                return vals.iloc[0] if len(vals) else None

            for label, kw in [(t["rev"], "营业总收入"), (t["profit"], "归母净利润")]:
                va, vb = latest(fin_a, kw), latest(fin_b, kw)
                rows.append({t["metric"]: label, a[1]: va, b[1]: vb})
            st.subheader(t["compare_table"])
            st.dataframe(pd.DataFrame(rows), use_container_width=True)

            ca, cb = st.columns(2)
            with ca:
                st.plotly_chart(bar_chart(fin_a, a[1]), use_container_width=True)
            with cb:
                st.plotly_chart(bar_chart(fin_b, b[1]), use_container_width=True)
        except Exception as e:
            st.warning(f"{t['no_data']}: {e}")

# ---- Tab 3: watchlist ----
with tab_watch:
    if "watch" not in st.session_state:
        st.session_state.watch = []

    watch_pick = pick_stock(t["add_watch"], "比亚迪")
    if watch_pick and st.button(t["add_watch"], key="add_watch_btn"):
        if watch_pick not in st.session_state.watch:
            if len(st.session_state.watch) < 5:
                st.session_state.watch.append(watch_pick)
            else:
                st.warning(t["watch_limit"])

    st.subheader(t["watch_list"])
    if not st.session_state.watch:
        st.info(t["watch_empty"])
    else:
        for i, (code, name) in enumerate(list(st.session_state.watch)):
            c1, c2, c3 = st.columns([3, 3, 1])
            c1.write(f"**{name}**")
            c2.write(code)
            if c3.button(t["remove"], key=f"del_{i}"):
                st.session_state.watch.pop(i)
                st.rerun()

st.divider()
st.caption(t["disclaimer"])
