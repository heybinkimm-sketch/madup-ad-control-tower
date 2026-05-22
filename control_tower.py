"""
control_tower.py — 매드업 광고 Control Tower (멀티 광고주)

clients/ 폴더 안의 광고주별 config.yaml + data/*.csv 를 자동으로 읽어
전체 이슈 감지 + 광고주별 드릴다운을 제공한다.

실행: control_tower_실행.bat  또는  python -m streamlit run control_tower.py --server.port 8503
"""
import glob
import os

import pandas as pd
import plotly.express as px
import streamlit as st

try:
    import yaml
    HAS_YAML = True
except ImportError:
    HAS_YAML = False

import prep

APP_DIR     = os.path.dirname(os.path.abspath(__file__))
CLIENTS_DIR = os.path.join(APP_DIR, "clients")

st.set_page_config(
    page_title="매드업 Control Tower",
    page_icon="🏢",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── 포맷 헬퍼 ─────────────────────────────────────────────────────────────────
def won(v):
    if pd.isna(v) or v == 0: return "-"
    if abs(v) >= 1e8: return f"{v/1e8:.1f}억원"
    if abs(v) >= 1e4: return f"{v/1e4:.0f}만원"
    return f"{v:,.0f}원"

def fmt_n(v):
    if pd.isna(v) or v == 0: return "-"
    if abs(v) >= 1e8: return f"{v/1e8:.1f}억"
    if abs(v) >= 1e4: return f"{v/1e4:.0f}만"
    return f"{v:,.0f}"

# ── 광고주 관리 ───────────────────────────────────────────────────────────────
def get_clients():
    os.makedirs(CLIENTS_DIR, exist_ok=True)
    return sorted(
        d for d in os.listdir(CLIENTS_DIR)
        if os.path.isdir(os.path.join(CLIENTS_DIR, d)) and not d.startswith(".")
    )

def load_config(name: str) -> dict:
    defaults = {
        "name": name,
        "key_metric": "구매CPA(원)",
        "alert_threshold": 1.3,
        "warn_threshold": 1.2,
    }
    path = os.path.join(CLIENTS_DIR, name, "config.yaml")
    if not os.path.exists(path) or not HAS_YAML:
        return defaults
    try:
        with open(path, encoding="utf-8") as f:
            return {**defaults, **(yaml.safe_load(f) or {})}
    except Exception:
        return defaults

def folder_sig(name: str):
    """data/ 하위 전체(서브폴더 포함) CSV 파일의 (상대경로, mtime) 튜플.
    파일이 추가·변경되면 값이 달라져 캐시가 자동 무효화된다."""
    data_dir = os.path.join(CLIENTS_DIR, name, "data")
    if not os.path.exists(data_dir):
        return ()
    entries = []
    for root, _, files in os.walk(data_dir):
        for f in files:
            if f.endswith(".csv"):
                fp = os.path.join(root, f)
                rel = os.path.relpath(fp, data_dir)
                entries.append((rel, os.path.getmtime(fp)))
    return tuple(sorted(entries))

@st.cache_data(show_spinner=False)
def load_client(_sig, name: str) -> pd.DataFrame:
    orig = prep.DATA_DIR
    prep.DATA_DIR = os.path.join(CLIENTS_DIR, name, "data")
    try:
        return prep.build_dataset()
    finally:
        prep.DATA_DIR = orig

# ── 집계 헬퍼 ─────────────────────────────────────────────────────────────────
def fix_dates(df: pd.DataFrame) -> pd.DataFrame:
    """날짜 컬럼의 시간 component 제거 (plotly x축 깨짐 방지)"""
    if "일" in df.columns:
        df = df.copy()
        df["일"] = pd.to_datetime(df["일"]).dt.normalize()
    return df

def tot(df: pd.DataFrame) -> pd.Series:
    """합산 후 파생지표 재계산한 Series 반환"""
    num = {c: "sum" for c in prep.NUMERIC_COLS if c in df.columns}
    if not num:
        return pd.Series(dtype=float)
    s = df.agg(num)
    return prep.add_metrics(s.to_frame().T).iloc[0]

# ── 이슈 감지 ─────────────────────────────────────────────────────────────────
def detect_issues(df: pd.DataFrame, cfg: dict) -> list:
    if df.empty:
        return [{"level": "error", "msg": "데이터 없음"}]
    key    = cfg["key_metric"]
    thresh = cfg.get("alert_threshold", 1.3)
    warn   = cfg.get("warn_threshold", 1.2)
    latest = df["일"].max()
    yday   = df[df["일"] == latest]
    last7  = df[df["일"] >= latest - pd.Timedelta(days=6)]

    issues = []
    if yday["비용"].sum() == 0:
        issues.append({"level": "error", "msg": f"어제({latest.date()}) 비용 집행 0원"})

    if key in df.columns:
        yd_val  = tot(yday).get(key) or 0
        avg_val = tot(last7).get(key) or 0
        if avg_val > 0 and not pd.isna(yd_val) and yd_val > 0:
            ratio = yd_val / avg_val
            msg   = f"{key} ({yd_val:,.0f}원 / 7일평균 {avg_val:,.0f}원)"
            if ratio >= thresh:
                issues.append({"level": "error", "msg": f"급등 ↑ {msg}"})
            elif ratio >= warn:
                issues.append({"level": "warn",  "msg": f"상승 ↗ {msg}"})

    return issues

def signal(issues: list) -> str:
    if not issues: return "🟢"
    return "🔴" if any(i["level"] == "error" for i in issues) else "🟡"

# ── 소재 파싱 (네이밍 컨벤션: VD/IM/CA_카테고리_A/B_번호) ─────────────────────
TYPE_MAP = {"VD": "영상", "IM": "이미지", "CA": "카탈로그", "RV": "반응형"}

def parse_cr(name: str) -> pd.Series:
    parts   = str(name).split("_")
    cr_type = TYPE_MAP.get(parts[0].upper(), parts[0]) if parts else "-"
    ab      = next((p for p in parts if p.upper() in ("A", "B", "C", "D")), "-")
    return pd.Series({"소재유형": cr_type, "AB버전": ab})


# ══════════════════════════════════════════════════════════════════════════════
# NAVIGATION
# ══════════════════════════════════════════════════════════════════════════════
clients = get_clients()

if "current_client" not in st.session_state:
    st.session_state.current_client = None

# 유효하지 않은 광고주가 남아있으면 초기화
if st.session_state.current_client and st.session_state.current_client not in clients:
    st.session_state.current_client = None

st.sidebar.title("🏢 Control Tower")
if st.sidebar.button("🔄 새로고침", use_container_width=True):
    st.cache_data.clear()
    st.session_state.current_client = None
    st.rerun()
if st.session_state.current_client:
    if st.sidebar.button("← 전체 현황으로", use_container_width=True):
        st.session_state.current_client = None
        st.rerun()

options     = ["📋 전체 현황"] + clients
cur_display = "📋 전체 현황" if not st.session_state.current_client else st.session_state.current_client
cur_idx     = options.index(cur_display) if cur_display in options else 0
selected    = st.sidebar.selectbox("뷰 선택", options, index=cur_idx)

# selectbox 변경 시만 session_state 업데이트 (버튼 클릭과 충돌 방지)
new_client = None if selected == "📋 전체 현황" else selected
if new_client != st.session_state.current_client:
    st.session_state.current_client = new_client
    st.rerun()

# ── 전체 광고주 데이터 프리로드 ──────────────────────────────────────────────
with st.spinner("광고주 데이터 불러오는 중…"):
    all_data    = {c: load_client(folder_sig(c), c)            for c in clients}
    all_configs = {c: load_config(c)                            for c in clients}
    all_issues  = {c: detect_issues(all_data[c], all_configs[c]) for c in clients}


# ══════════════════════════════════════════════════════════════════════════════
# 홈 — Control Tower 전체 현황
# ══════════════════════════════════════════════════════════════════════════════
if not st.session_state.current_client:
    st.title("🏢 매드업 광고 Control Tower")

    if not clients:
        st.info(
            "아직 광고주 데이터가 없어요.\n\n"
            "`clients/광고주명/config.yaml` 과 `clients/광고주명/data/*.csv` 를 추가해주세요."
        )
        st.stop()

    # 이슈 피드
    errors = [(c, i) for c in clients for i in all_issues[c] if i["level"] == "error"]
    warns  = [(c, i) for c in clients for i in all_issues[c] if i["level"] == "warn"]

    if errors or warns:
        with st.expander("🚨 이슈 피드", expanded=True):
            for c, i in errors:
                st.error(f"**{all_configs[c]['name']}** — {i['msg']}")
            for c, i in warns:
                st.warning(f"**{all_configs[c]['name']}** — {i['msg']}")
    else:
        st.success("✅ 오늘 감지된 이슈 없음")

    st.divider()
    st.subheader("📋 광고주별 어제 현황")

    for row_start in range(0, len(clients), 4):
        row  = clients[row_start:row_start + 4]
        cols = st.columns(4)
        for j, c in enumerate(row):
            df  = all_data[c]
            cfg = all_configs[c]
            iss = all_issues[c]
            key = cfg["key_metric"]
            sig = signal(iss)

            with cols[j]:
                with st.container(border=True):
                    st.markdown(f"**{sig} {cfg['name']}**")

                    if df.empty:
                        st.caption("데이터 없음")
                    else:
                        latest  = df["일"].max()
                        yd_tot  = tot(df[df["일"] == latest])
                        avg_tot = tot(df[df["일"] >= latest - pd.Timedelta(days=6)])

                        yd_cost = yd_tot.get("비용", 0) or 0
                        yd_kpi  = yd_tot.get(key)
                        avg_kpi = avg_tot.get(key)

                        st.metric("어제 광고비", won(yd_cost))
                        if yd_kpi and avg_kpi and avg_kpi > 0 and not pd.isna(yd_kpi):
                            delta = (yd_kpi - avg_kpi) / avg_kpi * 100
                            st.metric(
                                key, f"{yd_kpi:,.0f}원",
                                delta=f"{delta:+.1f}% vs 7일평균",
                                delta_color="inverse",
                            )
                        st.caption(f"기준일 {latest.date()}")

                    if st.button("상세 보기 →", key=f"go_{c}", use_container_width=True):
                        st.session_state.current_client = c
                        st.rerun()


# ══════════════════════════════════════════════════════════════════════════════
# 드릴다운 — 광고주 상세
# ══════════════════════════════════════════════════════════════════════════════
else:
    client_name = st.session_state.current_client
    df  = all_data.get(client_name, pd.DataFrame())
    cfg = all_configs.get(client_name, {})
    iss = all_issues.get(client_name, [])
    key = cfg.get("key_metric", "구매CPA(원)")

    st.title(f"📊 {cfg.get('name', client_name)}")

    if df.empty:
        st.warning("data/ 폴더에 CSV가 없어요. 파일을 넣고 새로고침해주세요.")
        st.stop()

    st.caption(
        f"데이터 기간 {df['일'].min().date()} ~ {df['일'].max().date()}  ·  {len(df):,}행"
    )

    # 사이드바 필터
    min_d, max_d = df["일"].min().date(), df["일"].max().date()
    date_sel = st.sidebar.date_input("기간", (min_d, max_d), min_value=min_d, max_value=max_d)
    if isinstance(date_sel, (list, tuple)) and len(date_sel) == 2:
        start_d, end_d = date_sel
    else:
        start_d = end_d = date_sel[0] if isinstance(date_sel, (list, tuple)) else date_sel

    def opts(col):
        return sorted(df[col].dropna().astype(str).unique()) if col in df.columns else []

    sel_ch = st.sidebar.multiselect("채널", opts("채널"), default=opts("채널"))

    mask = (df["일"].dt.date >= start_d) & (df["일"].dt.date <= end_d)
    if sel_ch:
        mask &= df["채널"].astype(str).isin(sel_ch)
    fdf = df[mask].copy()

    if fdf.empty:
        st.info("필터 조건에 맞는 데이터가 없습니다.")
        st.stop()

    # KPI 카드
    t = tot(fdf)
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("총 비용",  won(t.get("비용", 0)))
    c2.metric("총 클릭",  fmt_n(t.get("클릭", 0)))
    c3.metric("CTR",     f"{t.get('CTR(%)', 0):.2f}%")
    c4.metric("CPC",     won(t.get("CPC(원)", 0)))
    c5.metric(key,       won(t.get(key, 0)))
    st.divider()

    # 탭
    t_iss, t_time, t_ch, t_cr, t_gap, t_raw = st.tabs(
        ["🚦 이슈요약", "📈 추이", "📺 채널·캠페인", "🎨 소재", "🔍 채널vs앱플", "📄 원본"]
    )

    # 🚦 이슈요약
    with t_iss:
        if not iss:
            st.success("감지된 이슈 없음 🟢")
        for i in iss:
            (st.error if i["level"] == "error" else st.warning)(i["msg"])

        st.subheader("최근 7일 핵심 추이")
        latest  = fdf["일"].max()
        recent  = fdf[fdf["일"] >= latest - pd.Timedelta(days=6)]
        daily7  = fix_dates(prep.aggregate(recent, "일").sort_values("일"))
        ca, cb  = st.columns(2)
        with ca:
            st.plotly_chart(
                px.bar(daily7, x="일", y="비용", title="일자별 광고비"),
                use_container_width=True,
            )
        with cb:
            if key in daily7.columns:
                st.plotly_chart(
                    px.line(daily7, x="일", y=key, markers=True, title=f"일자별 {key}"),
                    use_container_width=True,
                )

    # 📈 추이
    with t_time:
        daily  = fix_dates(prep.aggregate(fdf, "일").sort_values("일"))
        y_cols = [c for c in ["비용", "매출_앱플"] if c in daily.columns]
        st.plotly_chart(
            px.line(daily, x="일", y=y_cols, markers=True, title="일자별 비용 추이"),
            use_container_width=True,
        )
        ca, cb = st.columns(2)
        with ca:
            st.plotly_chart(
                px.bar(daily, x="일", y="클릭", title="일자별 클릭"),
                use_container_width=True,
            )
        with cb:
            if key in daily.columns:
                st.plotly_chart(
                    px.line(daily, x="일", y=key, markers=True, title=f"일자별 {key}"),
                    use_container_width=True,
                )

    # 📺 채널·캠페인
    with t_ch:
        by_ch = prep.aggregate(fdf, "채널")
        ca, cb = st.columns(2)
        with ca:
            st.plotly_chart(
                px.bar(by_ch, x="채널", y="비용", title="채널별 비용", text_auto=".2s"),
                use_container_width=True,
            )
        with cb:
            if key in by_ch.columns:
                st.plotly_chart(
                    px.bar(by_ch, x="채널", y=key, title=f"채널별 {key}", text_auto=".0f"),
                    use_container_width=True,
                )
        st.subheader("캠페인별 성과")
        by_camp = prep.aggregate(fdf, "캠페인").sort_values("비용", ascending=False)
        show    = [c for c in ["캠페인", "노출", "클릭", "비용", "CTR(%)", "CPC(원)", key]
                   if c in by_camp.columns]
        st.dataframe(by_camp[show], use_container_width=True, hide_index=True)

    # 🎨 소재
    with t_cr:
        fdf2 = fdf.copy()
        parsed = fdf2["소재"].apply(parse_cr)
        fdf2   = pd.concat([fdf2, parsed], axis=1)

        type_agg = prep.aggregate(fdf2, "소재유형")
        ca, cb   = st.columns(2)
        with ca:
            st.plotly_chart(
                px.pie(type_agg, names="소재유형", values="비용", title="유형별 비용 비중"),
                use_container_width=True,
            )
        with cb:
            if key in type_agg.columns:
                st.plotly_chart(
                    px.bar(type_agg, x="소재유형", y=key, title=f"유형별 {key}"),
                    use_container_width=True,
                )

        by_cr  = prep.aggregate(fdf2, "소재").copy()
        parsed2 = by_cr["소재"].apply(parse_cr)
        by_cr  = pd.concat([by_cr, parsed2], axis=1)

        top_n  = st.slider("소재 수", 5, max(5, len(by_cr)), min(10, len(by_cr)))
        sort_m = st.radio(
            "정렬 기준",
            [m for m in ["비용", key] if m in by_cr.columns],
            horizontal=True,
        )
        top = by_cr.sort_values(sort_m, ascending=False).head(top_n)
        fig = px.bar(
            top, x=sort_m, y="소재", orientation="h",
            color="소재유형" if "소재유형" in top.columns else None,
            title=f"소재 Top {top_n} — {sort_m}",
        )
        fig.update_layout(yaxis={"categoryorder": "total ascending"})
        st.plotly_chart(fig, use_container_width=True)

        # AB 비교
        if "AB버전" in by_cr.columns:
            ab_agg = prep.aggregate(fdf2, "AB버전")
            if not ab_agg.empty and key in ab_agg.columns:
                st.subheader("A/B 버전 비교")
                st.plotly_chart(
                    px.bar(ab_agg, x="AB버전", y=key, title=f"AB버전별 {key}",
                           color="AB버전", text_auto=".0f"),
                    use_container_width=True,
                )

    # 🔍 채널 vs 앱플
    with t_gap:
        if "매출_채널" in fdf.columns and "매출_앱플" in fdf.columns:
            by_ch2 = prep.aggregate(fdf, "채널")
            melted = by_ch2.melt(
                id_vars="채널", value_vars=["매출_채널", "매출_앱플"],
                var_name="구분", value_name="매출",
            )
            st.plotly_chart(
                px.bar(melted, x="채널", y="매출", color="구분",
                       barmode="group", title="매출: 매체 보고 vs 앱플 어트리뷰션"),
                use_container_width=True,
            )
            show_gap = [c for c in ["채널", "매출_채널", "매출_앱플", "매출갭(원)", "매출갭률(%)"]
                        if c in by_ch2.columns]
            st.dataframe(by_ch2[show_gap], use_container_width=True, hide_index=True)
        else:
            st.info("매출 데이터가 없어 갭 분석을 표시할 수 없습니다.")

    # 📄 원본
    with t_raw:
        st.dataframe(fdf, use_container_width=True, hide_index=True)
        st.download_button(
            "⬇️ CSV 다운로드",
            data=fdf.to_csv(index=False).encode("utf-8-sig"),
            file_name=f"{client_name}_데이터.csv",
            mime="text/csv",
        )
