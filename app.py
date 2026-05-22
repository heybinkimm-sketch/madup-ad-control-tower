"""
app.py — 광고 성과 대시보드 (Streamlit)

실행: 대시보드_실행.bat 더블클릭   또는   python -m streamlit run app.py

data/ 폴더에 새 날짜 CSV를 넣고 브라우저에서 새로고침하면 자동 반영된다.
"""
import glob
import os

import pandas as pd
import plotly.express as px
import streamlit as st

import prep

st.set_page_config(page_title="광고 성과 대시보드", page_icon="📊", layout="wide")


# ── 데이터 로드 (파일이 바뀌면 캐시 자동 무효화) ───────────────
def folder_signature():
    """data/ 폴더의 파일명+수정시각 묶음. 파일이 바뀌면 값이 달라진다."""
    files = sorted(glob.glob(os.path.join(prep.DATA_DIR, "*.csv")))
    return tuple((os.path.basename(f), os.path.getmtime(f)) for f in files)


@st.cache_data(show_spinner="데이터 불러오는 중…")
def load_data(_signature):
    return prep.build_dataset()


df = load_data(folder_signature())

st.title("📊 광고 성과 대시보드")

if df.empty:
    st.warning(
        "data/ 폴더에 CSV가 없습니다.\n\n"
        "`data/` 폴더에 `YYYY-MM-DD_channel.csv` 와 `YYYY-MM-DD_appsflyer.csv` "
        "파일을 넣고 아래 새로고침 버튼을 눌러주세요."
    )
    if st.button("🔄 새로고침"):
        st.cache_data.clear()
        st.rerun()
    st.stop()


# ── 사이드바 필터 ──────────────────────────────────────────
st.sidebar.header("⚙️ 필터")

if st.sidebar.button("🔄 새로고침 (새 파일 반영)", use_container_width=True):
    st.cache_data.clear()
    st.rerun()

min_d, max_d = df["일"].min().date(), df["일"].max().date()
date_sel = st.sidebar.date_input(
    "기간", value=(min_d, max_d), min_value=min_d, max_value=max_d
)
if isinstance(date_sel, (list, tuple)) and len(date_sel) == 2:
    start_d, end_d = date_sel
else:  # 날짜를 하나만 고른 경우
    start_d = end_d = date_sel if not isinstance(date_sel, (list, tuple)) else date_sel[0]


def opts(col):
    return sorted(df[col].dropna().astype(str).unique()) if col in df.columns else []


sel_channel = st.sidebar.multiselect("채널", opts("채널"), default=opts("채널"))
sel_purpose = st.sidebar.multiselect("캠페인목적", opts("캠페인목적"), default=opts("캠페인목적"))
sel_group = st.sidebar.multiselect("그룹", opts("그룹"), default=opts("그룹"))

# ── 필터 적용 ──────────────────────────────────────────────
mask = (df["일"].dt.date >= start_d) & (df["일"].dt.date <= end_d)
if sel_channel:
    mask &= df["채널"].astype(str).isin(sel_channel)
if sel_purpose and "캠페인목적" in df.columns:
    mask &= df["캠페인목적"].astype(str).isin(sel_purpose)
if sel_group and "그룹" in df.columns:
    mask &= df["그룹"].astype(str).isin(sel_group)
fdf = df[mask].copy()

st.caption(
    f"기간 {start_d} ~ {end_d}  ·  {len(fdf):,}행  ·  "
    f"데이터 원본 기간 {min_d} ~ {max_d}"
)

if fdf.empty:
    st.info("선택한 필터에 해당하는 데이터가 없습니다.")
    st.stop()


# ── 핵심 지표 (KPI) ────────────────────────────────────────
def won(v):
    return f"{v:,.0f}원"


tot = prep.add_metrics(
    fdf[[c for c in prep.NUMERIC_COLS if c in fdf.columns]].sum().to_frame().T
).iloc[0]

c1, c2, c3, c4 = st.columns(4)
c1.metric("총 노출", f"{tot['노출']:,.0f}")
c2.metric("총 클릭", f"{tot['클릭']:,.0f}")
c3.metric("총 비용", won(tot["비용"]))
c4.metric("총 매출 (앱플)", won(tot["매출_앱플"]))

c5, c6, c7, c8 = st.columns(4)
c5.metric("평균 CTR", f"{tot['CTR(%)']:.2f}%")
c6.metric("평균 CPC", won(tot["CPC(원)"]))
c7.metric("ROAS", f"{tot['ROAS(%)']:,.0f}%")
c8.metric("구매 건수 (앱플)", f"{tot['구매_앱플']:,.0f}")

st.divider()

# ── 탭 ────────────────────────────────────────────────────
tab_time, tab_channel, tab_creative, tab_gap, tab_raw = st.tabs(
    ["📈 일자별 추이", "📺 채널·캠페인", "🎨 소재", "🔍 채널 vs 앱플 갭", "📄 원본 데이터"]
)

# 1) 일자별 추이
with tab_time:
    daily = prep.aggregate(fdf, "일").sort_values("일")
    fig = px.line(
        daily, x="일", y=["비용", "매출_앱플"],
        markers=True, title="일자별 비용 vs 매출",
        labels={"value": "원", "variable": "구분"},
    )
    st.plotly_chart(fig, use_container_width=True)

    col_a, col_b = st.columns(2)
    with col_a:
        fig2 = px.bar(daily, x="일", y="클릭", title="일자별 클릭 수")
        st.plotly_chart(fig2, use_container_width=True)
    with col_b:
        fig3 = px.line(daily, x="일", y="ROAS(%)", markers=True, title="일자별 ROAS(%)")
        st.plotly_chart(fig3, use_container_width=True)

# 2) 채널·캠페인
with tab_channel:
    by_channel = prep.aggregate(fdf, "채널")
    col_a, col_b = st.columns(2)
    with col_a:
        fig = px.bar(by_channel, x="채널", y="비용", title="채널별 비용", text_auto=".2s")
        st.plotly_chart(fig, use_container_width=True)
    with col_b:
        fig = px.bar(by_channel, x="채널", y="ROAS(%)", title="채널별 ROAS(%)", text_auto=".0f")
        st.plotly_chart(fig, use_container_width=True)

    st.subheader("캠페인별 성과")
    by_camp = prep.aggregate(fdf, "캠페인").sort_values("비용", ascending=False)
    st.dataframe(
        by_camp[["캠페인", "노출", "클릭", "비용", "구매_앱플", "매출_앱플",
                 "CTR(%)", "CPC(원)", "구매CPA(원)", "ROAS(%)"]],
        use_container_width=True, hide_index=True,
        column_config={
            "노출": st.column_config.NumberColumn(format="%d"),
            "클릭": st.column_config.NumberColumn(format="%d"),
            "비용": st.column_config.NumberColumn(format="%d"),
            "구매_앱플": st.column_config.NumberColumn(format="%d"),
            "매출_앱플": st.column_config.NumberColumn(format="%d"),
            "CTR(%)": st.column_config.NumberColumn(format="%.2f"),
            "CPC(원)": st.column_config.NumberColumn(format="%.0f"),
            "구매CPA(원)": st.column_config.NumberColumn(format="%.0f"),
            "ROAS(%)": st.column_config.NumberColumn(format="%.0f"),
        },
    )

# 3) 소재
with tab_creative:
    by_cr = prep.aggregate(fdf, "소재")
    top_n = st.slider("표시할 소재 수", 5, max(5, len(by_cr)), min(10, len(by_cr)))
    metric = st.radio("정렬 기준", ["매출_앱플", "ROAS(%)", "비용", "구매_앱플"], horizontal=True)
    top = by_cr.sort_values(metric, ascending=False).head(top_n)
    fig = px.bar(top, x=metric, y="소재", orientation="h", title=f"소재 Top {top_n} — {metric}")
    fig.update_layout(yaxis={"categoryorder": "total ascending"})
    st.plotly_chart(fig, use_container_width=True)
    st.dataframe(
        by_cr.sort_values(metric, ascending=False)[
            ["소재", "노출", "클릭", "비용", "구매_앱플", "매출_앱플", "CTR(%)", "ROAS(%)"]
        ],
        use_container_width=True, hide_index=True,
    )

# 4) 채널 보고 vs 앱스플라이어 어트리뷰션 갭
with tab_gap:
    st.markdown(
        "채널(매체)이 보고하는 매출과 앱스플라이어가 어트리뷰션한 매출의 차이입니다. "
        "보통 매체 보고값이 더 큽니다(중복 집계). 갭이 클수록 매체 수치를 그대로 믿기 어렵습니다."
    )
    by_ch = prep.aggregate(fdf, "채널")
    gap = by_ch.melt(
        id_vars="채널", value_vars=["매출_채널", "매출_앱플"],
        var_name="구분", value_name="매출",
    )
    fig = px.bar(gap, x="채널", y="매출", color="구분", barmode="group",
                 title="채널별 매출: 매체 보고 vs 앱플 어트리뷰션")
    st.plotly_chart(fig, use_container_width=True)
    st.dataframe(
        by_ch[["채널", "매출_채널", "매출_앱플", "매출갭(원)", "매출갭률(%)"]],
        use_container_width=True, hide_index=True,
        column_config={
            "매출_채널": st.column_config.NumberColumn(format="%d"),
            "매출_앱플": st.column_config.NumberColumn(format="%d"),
            "매출갭(원)": st.column_config.NumberColumn(format="%d"),
            "매출갭률(%)": st.column_config.NumberColumn(format="%.1f"),
        },
    )
    if (fdf["_조인상태"] != "양쪽 매칭").any():
        st.warning("일부 행이 한쪽 데이터에만 존재합니다. '원본 데이터' 탭의 _조인상태 컬럼을 확인하세요.")

# 5) 원본 데이터
with tab_raw:
    st.dataframe(fdf, use_container_width=True, hide_index=True)
    st.download_button(
        "⬇️ 조인된 데이터 CSV 다운로드",
        data=fdf.to_csv(index=False).encode("utf-8-sig"),
        file_name="광고데이터_조인결과.csv",
        mime="text/csv",
    )
