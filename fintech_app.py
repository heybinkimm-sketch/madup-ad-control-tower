"""
fintech_app.py — 핀테크 광고 성과 대시보드

실행: 핀테크_대시보드_실행.bat   또는   python -m streamlit run fintech_app.py
데이터: 이 파일과 같은 폴더의 fintech_raw.xlsx
"""
import os
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="핀테크 광고 대시보드", page_icon="💳", layout="wide")

RAW_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fintech_raw.xlsx")

FUNNEL_STEPS = ["광고클릭", "앱설치", "앱실행", "회원가입", "계좌개설", "첫거래", "반복사용", "자동이체설정", "추천완료"]
NUM_COLS = ["광고노출", "광고클릭", "광고비", "앱설치", "앱실행", "회원가입", "계좌개설", "첫거래", "반복사용", "자동이체설정", "추천완료"]


def _safe_div(a, b):
    import numpy as np
    return pd.Series(a.values / b.replace(0, float("nan")).values, index=a.index)


def add_metrics(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["CTR(%)"]       = _safe_div(df["광고클릭"],  df["광고노출"])  * 100
    df["CPC(원)"]      = _safe_div(df["광고비"],    df["광고클릭"])
    df["CPM(원)"]      = _safe_div(df["광고비"],    df["광고노출"])  * 1000
    df["설치CPA(원)"]  = _safe_div(df["광고비"],    df["앱설치"])
    df["가입CPA(원)"]  = _safe_div(df["광고비"],    df["회원가입"])
    df["계좌CPA(원)"]  = _safe_div(df["광고비"],    df["계좌개설"])
    df["첫거래CPA(원)"] = _safe_div(df["광고비"],   df["첫거래"])
    df["설치율(%)"]    = _safe_div(df["앱설치"],    df["광고클릭"])  * 100
    df["가입율(%)"]    = _safe_div(df["회원가입"],  df["광고클릭"])  * 100
    df["계좌율(%)"]    = _safe_div(df["계좌개설"],  df["광고클릭"])  * 100
    df["설치→실행(%)"] = _safe_div(df["앱실행"],    df["앱설치"])    * 100
    df["실행→가입(%)"] = _safe_div(df["회원가입"],  df["앱실행"])    * 100
    df["가입→계좌(%)"] = _safe_div(df["계좌개설"],  df["회원가입"])  * 100
    df["계좌→첫거래(%)"] = _safe_div(df["첫거래"],  df["계좌개설"])  * 100
    return df


def agg(df: pd.DataFrame, by) -> pd.DataFrame:
    if isinstance(by, str):
        by = [by]
    g = df.groupby(by, as_index=False, dropna=False)[NUM_COLS].sum()
    return add_metrics(g)


@st.cache_data(show_spinner="📂 데이터 로딩 중…")
def load_data(_mtime):
    df = pd.read_excel(RAW_PATH, sheet_name="raw")
    df["date"] = pd.to_datetime(df["date"])
    df["월"] = df["date"].dt.to_period("M").dt.to_timestamp()
    df["주"] = df["date"].dt.to_period("W").dt.to_timestamp()
    for c in NUM_COLS:
        df[c] = pd.to_numeric(df[c], errors="coerce").fillna(0)
    return add_metrics(df)


def won(v):
    return f"{v:,.0f}원" if pd.notna(v) else "-"


# ── 데이터 로드 ───────────────────────────────────────────────
try:
    mtime = os.path.getmtime(RAW_PATH)
except FileNotFoundError:
    st.error("fintech_raw.xlsx 파일을 찾을 수 없습니다. 같은 폴더에 파일을 넣어주세요.")
    st.stop()

df = load_data(mtime)

st.title("💳 핀테크 광고 성과 대시보드")

# ── 사이드바 ──────────────────────────────────────────────────
with st.sidebar:
    st.header("⚙️ 필터")
    if st.button("🔄 새로고침", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

    min_d, max_d = df["date"].min().date(), df["date"].max().date()
    date_sel = st.date_input("기간", (min_d, max_d), min_value=min_d, max_value=max_d)
    start_d = date_sel[0] if isinstance(date_sel, (list, tuple)) else date_sel
    end_d   = date_sel[1] if isinstance(date_sel, (list, tuple)) and len(date_sel) == 2 else start_d

    def opts(col):
        return sorted(df[col].dropna().astype(str).unique())

    sel_ch  = st.multiselect("채널",       opts("channel"),            default=opts("channel"))
    sel_obj = st.multiselect("캠페인목적", opts("campaign_objective"), default=opts("campaign_objective"))
    sel_fmt = st.multiselect("소재형식",   opts("creative_format"),    default=opts("creative_format"))
    sel_grp = st.multiselect("그룹",       opts("ad_group"),           default=opts("ad_group"))

# ── 필터 적용 ─────────────────────────────────────────────────
mask = (df["date"].dt.date >= start_d) & (df["date"].dt.date <= end_d)
if sel_ch:  mask &= df["channel"].astype(str).isin(sel_ch)
if sel_obj: mask &= df["campaign_objective"].astype(str).isin(sel_obj)
if sel_fmt: mask &= df["creative_format"].astype(str).isin(sel_fmt)
if sel_grp: mask &= df["ad_group"].astype(str).isin(sel_grp)
fdf = df[mask]

st.caption(f"기간 {start_d} ~ {end_d} · {len(fdf):,}행")

if fdf.empty:
    st.info("선택한 필터에 해당하는 데이터가 없습니다.")
    st.stop()

# ── KPI 집계 ─────────────────────────────────────────────────
tot = add_metrics(fdf[NUM_COLS].sum().to_frame().T).iloc[0]

col = st.columns(5)
col[0].metric("총 광고비",    won(tot["광고비"]))
col[1].metric("총 앱설치",    f"{tot['앱설치']:,.0f}")
col[2].metric("총 회원가입",  f"{tot['회원가입']:,.0f}")
col[3].metric("총 계좌개설",  f"{tot['계좌개설']:,.0f}")
col[4].metric("총 첫거래",    f"{tot['첫거래']:,.0f}")

col2 = st.columns(5)
col2[0].metric("CTR",         f"{tot['CTR(%)']:.2f}%")
col2[1].metric("CPC",         won(tot["CPC(원)"]))
col2[2].metric("설치CPA",     won(tot["설치CPA(원)"]))
col2[3].metric("가입CPA",     won(tot["가입CPA(원)"]))
col2[4].metric("계좌CPA",     won(tot["계좌CPA(원)"]))

st.divider()

# ── 탭 ───────────────────────────────────────────────────────
tab_funnel, tab_trend, tab_channel, tab_creative, tab_raw = st.tabs(
    ["🔽 전환 퍼널", "📈 추이", "📺 채널·캠페인", "🎨 소재 분석", "📄 원본 데이터"]
)

# 1) 전환 퍼널
with tab_funnel:
    st.subheader("전체 퍼널")
    funnel_vals = [int(tot[s]) for s in FUNNEL_STEPS]
    fig_funnel = go.Figure(go.Funnel(
        y=FUNNEL_STEPS, x=funnel_vals,
        textposition="inside",
        textinfo="value+percent initial",
        marker=dict(color=px.colors.sequential.Blues_r[:len(FUNNEL_STEPS)])
    ))
    fig_funnel.update_layout(title="광고클릭 → 추천완료 퍼널", height=480)
    st.plotly_chart(fig_funnel, use_container_width=True)

    st.subheader("단계별 전환율 (직전 단계 대비 %)")
    rates = []
    for i in range(1, len(FUNNEL_STEPS)):
        a, b = FUNNEL_STEPS[i-1], FUNNEL_STEPS[i]
        rate = (tot[b] / tot[a] * 100) if tot[a] > 0 else 0
        rates.append({"단계": f"{a} → {b}", "전환율(%)": round(rate, 1)})
    rate_df = pd.DataFrame(rates)
    fig_rate = px.bar(rate_df, x="단계", y="전환율(%)", text_auto=".1f",
                      title="단계별 전환율(%)", color="전환율(%)",
                      color_continuous_scale="Blues")
    fig_rate.update_layout(showlegend=False, coloraxis_showscale=False)
    st.plotly_chart(fig_rate, use_container_width=True)

    # 채널별 퍼널 비교
    st.subheader("채널별 퍼널 비교")
    by_ch = agg(fdf, "channel")
    funnel_steps_sel = st.multiselect(
        "비교할 단계 선택",
        FUNNEL_STEPS, default=["광고클릭", "앱설치", "회원가입", "계좌개설", "첫거래"],
        key="funnel_ch_steps"
    )
    if funnel_steps_sel:
        melted = by_ch.melt(id_vars="channel", value_vars=funnel_steps_sel, var_name="단계", value_name="수")
        fig_ch_funnel = px.bar(melted, x="단계", y="수", color="channel", barmode="group",
                               title="채널별 전환 비교")
        st.plotly_chart(fig_ch_funnel, use_container_width=True)

# 2) 추이
with tab_trend:
    granularity = st.radio("집계 단위", ["월별", "주별", "일별"], horizontal=True)
    grp_key = {"월별": "월", "주별": "주", "일별": "date"}[granularity]
    trend = agg(fdf, grp_key).sort_values(grp_key)
    trend[grp_key] = trend[grp_key].astype(str).str[:10]

    col_a, col_b = st.columns(2)
    with col_a:
        fig = px.bar(trend, x=grp_key, y="광고비", title=f"{granularity} 광고비",
                     labels={grp_key: "", "광고비": "원"})
        st.plotly_chart(fig, use_container_width=True)
    with col_b:
        fig = px.line(trend, x=grp_key, y=["회원가입", "계좌개설", "첫거래"],
                      markers=True, title=f"{granularity} 핵심 전환",
                      labels={"value": "건", "variable": "지표", grp_key: ""})
        st.plotly_chart(fig, use_container_width=True)

    col_c, col_d = st.columns(2)
    with col_c:
        fig = px.line(trend, x=grp_key, y=["가입CPA(원)", "계좌CPA(원)"],
                      markers=True, title=f"{granularity} CPA 추이",
                      labels={"value": "원", "variable": "지표", grp_key: ""})
        st.plotly_chart(fig, use_container_width=True)
    with col_d:
        fig = px.line(trend, x=grp_key, y="CTR(%)", markers=True,
                      title=f"{granularity} CTR 추이",
                      labels={grp_key: ""})
        st.plotly_chart(fig, use_container_width=True)

# 3) 채널·캠페인
with tab_channel:
    by_ch = agg(fdf, "channel")

    c1, c2 = st.columns(2)
    with c1:
        fig = px.bar(by_ch, x="channel", y="광고비", title="채널별 광고비", text_auto=".2s")
        st.plotly_chart(fig, use_container_width=True)
    with c2:
        fig = px.bar(by_ch, x="channel",
                     y=["설치CPA(원)", "가입CPA(원)", "계좌CPA(원)"],
                     barmode="group", title="채널별 CPA 비교",
                     labels={"value": "원", "variable": "CPA 종류"})
        st.plotly_chart(fig, use_container_width=True)

    # 캠페인목적 × 그룹 비교
    st.subheader("캠페인목적 × 그룹별 성과")
    by_obj_grp = agg(fdf, ["campaign_objective", "ad_group"])
    metric_sel = st.selectbox("지표 선택",
        ["가입CPA(원)", "계좌CPA(원)", "설치CPA(원)", "CTR(%)", "광고비", "회원가입", "계좌개설"],
        key="obj_grp_metric")
    fig = px.bar(by_obj_grp, x="campaign_objective", y=metric_sel,
                 color="ad_group", barmode="group",
                 title=f"캠페인목적 × 그룹  —  {metric_sel}",
                 labels={"campaign_objective": "캠페인목적", "ad_group": "그룹"})
    st.plotly_chart(fig, use_container_width=True)

    # 채널×캠페인목적 히트맵
    st.subheader("채널 × 캠페인목적 히트맵")
    hm_metric = st.selectbox("히트맵 지표",
        ["계좌CPA(원)", "가입CPA(원)", "CTR(%)", "광고비"], key="hm_metric")
    by_ch_obj = agg(fdf, ["channel", "campaign_objective"])
    pivot = by_ch_obj.pivot(index="channel", columns="campaign_objective", values=hm_metric)
    fig_hm = px.imshow(pivot, text_auto=".0f", aspect="auto",
                       title=f"채널 × 캠페인목적  —  {hm_metric}",
                       color_continuous_scale="RdYlGn_r")
    st.plotly_chart(fig_hm, use_container_width=True)

# 4) 소재 분석
with tab_creative:
    by_fmt = agg(fdf, "creative_format")

    c1, c2 = st.columns(2)
    with c1:
        fig = px.bar(by_fmt, x="creative_format", y="광고비", text_auto=".2s",
                     title="소재형식별 광고비")
        st.plotly_chart(fig, use_container_width=True)
    with c2:
        fig = px.bar(by_fmt, x="creative_format",
                     y=["가입CPA(원)", "계좌CPA(원)"],
                     barmode="group", title="소재형식별 CPA",
                     labels={"value": "원", "variable": "CPA"})
        st.plotly_chart(fig, use_container_width=True)

    st.subheader("소재형식 × 채널 성과 비교")
    fmt_ch_metric = st.selectbox("지표",
        ["계좌CPA(원)", "가입CPA(원)", "CTR(%)", "회원가입", "계좌개설"],
        key="fmt_ch_metric")
    by_fmt_ch = agg(fdf, ["creative_format", "channel"])
    fig = px.bar(by_fmt_ch, x="creative_format", y=fmt_ch_metric,
                 color="channel", barmode="group",
                 title=f"소재형식 × 채널  —  {fmt_ch_metric}",
                 labels={"creative_format": "소재형식"})
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("소재형식별 퍼널 전환율")
    by_fmt_funnel = agg(fdf, "creative_format")
    steps_display = ["설치율(%)", "설치→실행(%)", "실행→가입(%)", "가입→계좌(%)", "계좌→첫거래(%)"]
    melted_funnel = by_fmt_funnel.melt(id_vars="creative_format", value_vars=steps_display,
                                        var_name="전환 단계", value_name="전환율(%)")
    fig = px.bar(melted_funnel, x="전환 단계", y="전환율(%)", color="creative_format",
                 barmode="group", title="소재형식별 단계 전환율(%)")
    st.plotly_chart(fig, use_container_width=True)

# 5) 원본 데이터
with tab_raw:
    display_cols = ["date", "channel", "campaign_id", "campaign_objective",
                    "ad_group", "creative_format"] + NUM_COLS + ["가입CPA(원)", "계좌CPA(원)", "CTR(%)"]
    display_cols = [c for c in display_cols if c in fdf.columns]
    st.dataframe(fdf[display_cols].reset_index(drop=True), use_container_width=True, hide_index=True)
    st.download_button(
        "⬇️ CSV 다운로드",
        data=fdf[display_cols].to_csv(index=False).encode("utf-8-sig"),
        file_name="핀테크_광고_분석결과.csv",
        mime="text/csv",
    )
