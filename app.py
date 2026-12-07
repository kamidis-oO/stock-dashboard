"""
A 股财报看板 v3
- 语言切换（中文 / English）
- 搜索股票（名称或代码）
- 最新财报 + 同比（红涨绿跌）
- 涨跌幅：5天 / 1月 / 6月 / 1年 / 2年 / 3年
- 分红（最近几次）
- 营收/净利润柱状图
- 详细指标折叠（用户自己选）
- 对比（同行业提示）
- 自选股
- 导出 CSV

运行：streamlit run app.py
"""

import os
from datetime import datetime

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="A-Share Dashboard", page_icon="📊", layout="wide")

# ---------------- i18n ----------------
T = {
    "中文": {
        "lang_label": "语言 / Language",
        "title": "📊 A 股财报看板",
        "caption": "搜索股票（名称或代码），看最新财报、同比、分红和涨跌幅",
        "search": "搜索股票（名称或代码）",
        "found": "找到",
        "notfound": "没找到",
        "try": "换个关键词试试（如「茅台」「银行」）",
        "empty": "输入股票名称或代码开始",
        "company": "公司",
        "industry": "行业",
        "code": "代码",
        "latest": "最新报告期",
        "rev": "营业收入",
        "profit": "净利润",
        "yoy": "同比",
        "gross": "毛利率",
        "net": "净利率",
        "roe": "ROE",
        "pe": "市盈率 PE(TTM)",
        "pb": "市净率 PB",
        "performance": "📈 涨跌幅",
        "perf_note": "按前复权收盘价计算",
        "dividend": "💰 分红（最近 5 次）",
        "div_date": "公告日期",
        "div_type": "类型",
        "div_ratio": "每10股派息(元)",
        "div_ex": "除权日",
        "chart": "营收 / 净利润趋势（元）",
        "valuation": "💰 估值",
        "pe_chart": "PE 走势（近一年）",
        "details": "🔧 详细财务指标（点击展开）",
        "export": "⬇️ 导出 CSV",
        "disclaimer": "数据来源：akshare（公开数据）· 仅供学习研究，不构成投资建议",
        "tab_report": "最新财报",
        "tab_compare": "对比",
        "tab_watch": "自选股",
        "pick_a": "股票 A",
        "pick_b": "股票 B",
        "compare_table": "📊 关键指标对比",
        "compare_note": "提示：不同行业的公司财务结构差异很大，建议同行业对比",
        "add_watch": "加到自选",
        "watch_list": "自选股",
        "watch_empty": "自选股是空的，搜索一只加进来。",
        "watch_limit": "免费版最多 5 只（Pro 无限制）",
        "remove": "删除",
        "pro": "⭐ Pro 版（规划中）：无限制对比、自选股、导出 PDF、邮件提醒",
        "no_data": "没有数据",
        "metric": "指标",
        "period": "报告期",
        "days5": "5天",
        "days30": "1月",
        "days180": "6月",
        "days365": "1年",
        "days730": "2年",
        "days1095": "3年",
    },
    "English": {
        "lang_label": "Language / 语言",
        "title": "📊 A-Share Financial Dashboard",
        "caption": "Search a stock (name or code) for latest financials, YoY, dividends and performance",
        "search": "Search stock (name or code)",
        "found": "Found",
        "notfound": "Not found",
        "try": "Try another keyword",
        "empty": "Type a stock name or code to start",
        "company": "Company",
        "industry": "Industry",
        "code": "Code",
        "latest": "Latest period",
        "rev": "Revenue",
        "profit": "Net profit",
        "yoy": "YoY",
        "gross": "Gross margin",
        "net": "Net margin",
        "roe": "ROE",
        "pe": "P/E (TTM)",
        "pb": "P/B",
        "performance": "📈 Performance",
        "perf_note": "Based on forward-adjusted close price",
        "dividend": "💰 Dividends (last 5)",
        "div_date": "Announce date",
        "div_type": "Type",
        "div_ratio": "Per 10 shares (CNY)",
        "div_ex": "Ex-date",
        "chart": "Revenue / Net Profit Trend (CNY)",
        "valuation": "💰 Valuation",
        "pe_chart": "P/E Trend (last year)",
        "details": "🔧 Detailed ratios (click to expand)",
        "export": "⬇️ Export CSV",
        "disclaimer": "Source: akshare (public data) · For research only, not investment advice",
        "tab_report": "Latest report",
        "tab_compare": "Compare",
        "tab_watch": "Watchlist",
        "pick_a": "Stock A",
        "pick_b": "Stock B",
        "compare_table": "📊 Key metrics comparison",
        "compare_note": "Tip: companies in different industries have very different structures — compare within the same industry",
        "add_watch": "Add to watchlist",
        "watch_list": "Watchlist",
        "watch_empty": "Watchlist is empty. Search a stock and add it.",
        "watch_limit": "Free plan: max 5 stocks (Pro: unlimited)",
        "remove": "Remove",
        "pro": "⭐ Pro (planned): unlimited compare, watchlist, PDF export, email alerts",
        "no_data": "No data",
        "metric": "Metric",
        "period": "Period",
        "days5": "5 days",
        "days30": "1 month",
        "days180": "6 months",
        "days365": "1 year",
        "days730": "2 years",
        "days1095": "3 years",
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
    return ak.stock_financial_analysis_indicator(symbol=code, start_year="2021")


@st.cache_data(ttl=3600, show_spinner=False)
def load_valuation(code: str, indicator: str):
    import akshare as ak
    return ak.stock_zh_valuation_baidu(symbol=code, indicator=indicator, period="近一年")


@st.cache_data(ttl=3600, show_spinner=False)
def load_price(code: str):
    import akshare as ak
    prefix = "sh" if code.startswith("6") else "sz"
    end = datetime.now().strftime("%Y%m%d")
    df = ak.stock_zh_a_hist_tx(symbol=f"{prefix}{code}", start_date="20200101", end_date=end, adjust="qfq")
    df["date"] = pd.to_datetime(df["date"])
    return df.sort_values("date").reset_index(drop=True)


@st.cache_data(ttl=3600, show_spinner=False)
def load_dividends(code: str):
    import akshare as ak
    return ak.stock_dividend_cninfo(symbol=code)


NAME_MAP = {
    "600519": ("贵州茅台", "白酒"), "000858": ("五粮液", "白酒"), "600036": ("招商银行", "银行"),
    "000001": ("平安银行", "银行"), "601318": ("中国平安", "保险"), "600030": ("中信证券", "证券"),
    "300750": ("宁德时代", "电池"), "002594": ("比亚迪", "汽车"), "601012": ("隆基绿能", "光伏"),
    "600276": ("恒瑞医药", "医药"), "000333": ("美的集团", "家电"), "000651": ("格力电器", "家电"),
    "600887": ("伊利股份", "食品"), "601899": ("紫金矿业", "有色"), "600900": ("长江电力", "电力"),
    "601919": ("中远海控", "航运"),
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


def pick_stock(label: str, default: str = "贵州茅台", key_suffix: str = ""):
    q = st.text_input(label, value=default, key=f"q_{label}{key_suffix}")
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
    return fin


def row_of(fin, keyword):
    for idx in fin.index:
        if keyword in str(idx):
            return idx
    return None


def row_values(fin, keyword):
    row = row_of(fin, keyword)
    if not row:
        return None
    series = fin.loc[row]
    if isinstance(series, pd.DataFrame):
        series = series.iloc[0]
    return pd.to_numeric(series, errors="coerce")


def yoy_of(fin, keyword):
    """最新一期的数值和同比%"""
    vals = row_values(fin, keyword)
    if vals is None or len(vals) == 0:
        return None, None
    latest_col = vals.index[0]
    cur = vals.iloc[0]
    prev = None
    try:
        y = str(int(str(latest_col)[:4]) - 1) + str(latest_col)[4:]
        if y in vals.index:
            prev = vals.loc[y]
    except Exception:
        pass
    if pd.isna(cur):
        return None, None
    if prev is None or pd.isna(prev) or prev == 0:
        return cur, None
    return cur, (cur - prev) / abs(prev) * 100


def fmt_amount(v):
    if v is None or pd.isna(v):
        return "-"
    try:
        v = float(v)
        if abs(v) >= 1e8:
            return f"{v / 1e8:.1f} 亿"
        return f"{v / 1e4:.0f} 万"
    except Exception:
        return str(v)


def delta_html(pct):
    if pct is None:
        return "-"
    color = "#ef4444" if pct >= 0 else "#22c55e"
    sign = "+" if pct >= 0 else ""
    return f'<span style="color:{color};font-weight:600">{sign}{pct:.1f}%</span>'


def perf_pct(df, days):
    if df is None or len(df) < days + 1:
        return None
    cur = float(df["close"].iloc[-1])
    past = float(df["close"].iloc[-1 - days])
    if past == 0:
        return None
    return (cur / past - 1) * 100


def bar_chart(fin, title):
    periods = list(fin.columns[:8])
    fig = go.Figure()
    for kw, name in [("营业总收入", t["rev"]), ("归母净利润", t["profit"])]:
        vals = row_values(fin, kw)
        if vals is None:
            continue
        vals = vals.reindex(periods)
        fig.add_trace(go.Bar(name=name, x=periods, y=vals))
    fig.update_layout(
        barmode="group", title=title,
        xaxis_title=t["period"], yaxis_title="",
        legend=dict(orientation="h"), xaxis_type="category",
        margin=dict(l=10, r=10, t=50, b=10),
    )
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
        if not pe_df.empty:
            fig = go.Figure()
            fig.add_trace(go.Scatter(x=pe_df["date"], y=pe_df["value"], mode="lines", name="PE(TTM)"))
            fig.update_layout(title=t["pe_chart"], xaxis_title="", yaxis_title="PE", height=280,
                              margin=dict(l=10, r=10, t=40, b=10))
            st.plotly_chart(fig, use_container_width=True)
    except Exception as e:
        st.warning(f"{t['no_data']}: {e}")


def dividend_block(code: str):
    try:
        div = load_dividends(code)
        if div is None or div.empty:
            st.info(t["no_data"])
            return
        keep = [c for c in ["实施方案公告日期", "分红类型", "派息比例", "除权日"] if c in div.columns]
        d = div[keep].copy()
        d.columns = [t["div_date"], t["div_type"], t["div_ratio"], t["div_ex"]][:len(keep)]
        if t["div_date"] in d.columns:
            d = d.sort_values(t["div_date"], ascending=False)
        d = d.head(5)
        st.dataframe(d, use_container_width=True, hide_index=True)
    except Exception as e:
        st.info(f"{t['no_data']}: {e}")


# ---------------- UI ----------------
st.title(t["title"])
st.caption(t["caption"])
st.sidebar.caption(t["pro"])

tab_report, tab_compare, tab_watch = st.tabs([t["tab_report"], t["tab_compare"], t["tab_watch"]])

# ---- Tab 1 ----
with tab_report:
    picked = pick_stock(t["search"])
    if picked:
        code, name = picked
        info = NAME_MAP.get(code, (name, "-"))

        try:
            fin = get_fin_table(code)
            latest_col = str(fin.columns[0]) if fin is not None else "-"
        except Exception:
            fin = None
            latest_col = "-"

        c1, c2, c3 = st.columns(3)
        c1.metric(t["company"], info[0])
        c2.metric(t["industry"], info[1])
        c3.metric(t["code"], code)
        st.caption(f"{t['latest']}：{latest_col}")

        # 关键数据 + 同比
        if fin is not None:
            rev, rev_yoy = yoy_of(fin, "营业总收入")
            profit, profit_yoy = yoy_of(fin, "归母净利润")
            k1, k2 = st.columns(2)
            with k1:
                st.metric(t["rev"], fmt_amount(rev), delta=f"{rev_yoy:+.1f}%" if rev_yoy is not None else None)
            with k2:
                st.metric(t["profit"], fmt_amount(profit), delta=f"{profit_yoy:+.1f}%" if profit_yoy is not None else None)

        # 涨跌幅
        st.subheader(t["performance"])
        st.caption(t["perf_note"])
        try:
            px = load_price(code)
            periods = [("days5", 5), ("days30", 22), ("days180", 132), ("days365", 250), ("days730", 500), ("days1095", 750)]
            cols = st.columns(3)
            for i, (label, days) in enumerate(periods):
                pct = perf_pct(px, days)
                with cols[i % 3]:
                    st.metric(t[label], f"{pct:+.1f}%" if pct is not None else "-")
        except Exception as e:
            st.info(f"{t['no_data']}: {e}")

        st.divider()
        st.subheader(t["valuation"])
        valuation_block(code)

        st.divider()
        st.subheader(t["dividend"])
        dividend_block(code)

        st.divider()
        st.subheader(t["chart"])
        if fin is not None:
            st.plotly_chart(bar_chart(fin, t["chart"]), use_container_width=True)

        st.divider()
        with st.expander(t["details"], expanded=False):
            try:
                ind = load_indicators(code)
                ind = ind.iloc[::-1].reset_index(drop=True)  # 最新在前
                pick_cols = st.multiselect(
                    "选择指标 / Columns",
                    options=list(ind.columns),
                    default=[c for c in ind.columns if any(k in c for k in ["日期", "销售毛利率", "销售净利率", "净资产收益率", "资产负债率"])],
                )
                if pick_cols:
                    st.dataframe(ind[pick_cols].head(12), use_container_width=True, hide_index=True)
                csv = ind.to_csv(index=False).encode("utf-8-sig")
                st.download_button(t["export"], data=csv, file_name=f"{code}_ratios.csv", mime="text/csv")
            except Exception as e:
                st.warning(f"{t['no_data']}: {e}")

# ---- Tab 2 ----
with tab_compare:
    st.caption(t["compare_note"])
    col_a, col_b = st.columns(2)
    with col_a:
        a = pick_stock(t["pick_a"], "贵州茅台", "_a")
    with col_b:
        b = pick_stock(t["pick_b"], "五粮液", "_b")

    if a and b:
        try:
            fin_a, fin_b = get_fin_table(a[0]), get_fin_table(b[0])
            rows = []
            for kw, label in [("营业总收入", t["rev"]), ("归母净利润", t["profit"])]:
                va, _ = yoy_of(fin_a, kw)
                vb, _ = yoy_of(fin_b, kw)
                rows.append({t["metric"]: label, a[1]: fmt_amount(va), b[1]: fmt_amount(vb)})
            st.subheader(t["compare_table"])
            st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
        except Exception as e:
            st.warning(f"{t['no_data']}: {e}")

# ---- Tab 3 ----
with tab_watch:
    if "watch" not in st.session_state:
        st.session_state.watch = []

    watch_pick = pick_stock(t["add_watch"], "比亚迪", "_w")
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
