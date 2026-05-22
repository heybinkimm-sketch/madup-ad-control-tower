"""
prep.py — 광고 데이터 전처리 모듈

data/ 폴더 안의 채널 CSV와 앱스플라이어 CSV를 전부 읽어서
날짜·채널·캠페인·그룹·소재 기준으로 조인하고 파생지표를 계산한다.

- app.py(대시보드)가 이 모듈을 import 해서 사용한다.
- 이 파일을 직접 실행하면(python prep.py) 조인 결과를 _조인결과.csv 로 저장한다.

새 날짜 파일을 data/ 폴더(또는 data/channel/, data/appsflyer/ 서브폴더)에 넣기만 하면 자동으로 함께 처리된다.

지원하는 폴더 구조:
  A) 플랫 구조: data/*channel*.csv, data/*appsflyer*.csv  (기존)
  B) 서브폴더 구조: data/channel/YYYY-MM-DD.csv, data/appsflyer/YYYY-MM-DD.csv  (신규)
"""
from __future__ import annotations

import glob
import os

import numpy as np
import pandas as pd

# ── 경로 설정 ──────────────────────────────────────────────
APP_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(APP_DIR, "data")

# ── 채널명 매핑 ────────────────────────────────────────────
# 앱스플라이어의 '미디어소스' 표기를 채널 데이터의 '채널' 표기로 통일.
# 새 매체가 생기면 여기에 한 줄만 추가하면 된다.
MEDIA_SOURCE_TO_CHANNEL = {
    "googleadwords_int": "구글",
    "Facebook Ads": "메타",
    "naver_search": "네이버",
}

# 조인 기준 키: 날짜 · 채널 · 캠페인 · 그룹 · 소재
JOIN_KEYS = ["일", "채널", "캠페인", "그룹", "소재"]

# 합산이 의미 있는 숫자 컬럼(집계·결측처리 대상)
NUMERIC_COLS = [
    "노출", "클릭", "비용",
    "회원가입_채널", "구매_채널", "매출_채널",
    "클릭_앱플", "회원가입_앱플", "구매_앱플", "매출_앱플",
]


def _read_csv(path: str) -> pd.DataFrame:
    """한글 CSV 대응: utf-8 우선, 실패 시 cp949(euc-kr)로 읽는다."""
    last_err: Exception | None = None
    for enc in ("utf-8-sig", "utf-8", "cp949"):
        try:
            return pd.read_csv(path, encoding=enc)
        except (UnicodeDecodeError, UnicodeError) as e:
            last_err = e
    raise RuntimeError(f"CSV 인코딩을 인식하지 못했습니다: {path}") from last_err


def _read_many(pattern: str, base_dir: str | None = None) -> pd.DataFrame:
    """지정 폴더에서 패턴에 맞는 CSV를 모두 읽어 하나로 합친다."""
    _dir = base_dir or DATA_DIR
    files = sorted(glob.glob(os.path.join(_dir, pattern)))
    frames = []
    for f in files:
        df = _read_csv(f)
        df["_원본파일"] = os.path.basename(f)
        frames.append(df)
    if not frames:
        return pd.DataFrame()
    return pd.concat(frames, ignore_index=True)


def _safe_div(a, b):
    """0으로 나누면 NaN을 반환하는 안전한 나눗셈."""
    a = pd.to_numeric(a, errors="coerce")
    b = pd.to_numeric(b, errors="coerce")
    return np.where((b > 0) & b.notna(), a / b.replace(0, np.nan), np.nan)


def add_metrics(df: pd.DataFrame) -> pd.DataFrame:
    """노출·클릭·비용·전환 컬럼으로부터 광고 파생지표를 계산해 붙인다.

    집계(groupby) 후에도 다시 호출하면 합산값 기준으로 지표가 재계산된다.
    """
    df = df.copy()
    df["CTR(%)"] = _safe_div(df["클릭"], df["노출"]) * 100
    df["CPC(원)"] = _safe_div(df["비용"], df["클릭"])
    df["CPM(원)"] = _safe_div(df["비용"], df["노출"]) * 1000
    df["가입CPA(원)"] = _safe_div(df["비용"], df["회원가입_앱플"])
    df["구매CPA(원)"] = _safe_div(df["비용"], df["구매_앱플"])
    df["ROAS(%)"] = _safe_div(df["매출_앱플"], df["비용"]) * 100
    df["가입전환율(%)"] = _safe_div(df["회원가입_앱플"], df["클릭"]) * 100
    df["구매전환율(%)"] = _safe_div(df["구매_앱플"], df["클릭"]) * 100
    # 채널 보고 매출 vs 앱스플라이어 어트리뷰션 매출의 차이
    df["매출갭(원)"] = df["매출_채널"] - df["매출_앱플"]
    df["매출갭률(%)"] = _safe_div(df["매출_채널"] - df["매출_앱플"], df["매출_채널"]) * 100
    return df


def load_channel() -> pd.DataFrame:
    """채널 데이터를 읽어 정리한다.
    서브폴더 구조(data/channel/*.csv) 우선, 없으면 플랫 구조(*channel*.csv) 사용."""
    subfolder = os.path.join(DATA_DIR, "channel")
    if os.path.isdir(subfolder):
        df = _read_many("*.csv", subfolder)
    else:
        df = _read_many("*channel*.csv")
    if df.empty:
        return df
    # 같은 날짜 파일을 재다운로드한 경우 대비 — 키 중복 제거
    df = df.drop_duplicates(subset=["일", "채널", "캠페인", "그룹", "소재"], keep="last")
    # 채널 데이터의 전환 컬럼에 _채널 접미사
    df = df.rename(columns={
        "회원가입": "회원가입_채널",
        "구매": "구매_채널",
        "구매매출": "매출_채널",
    })
    return df


def load_appsflyer() -> pd.DataFrame:
    """앱스플라이어 데이터를 읽어 정리한다.
    서브폴더 구조(data/appsflyer/*.csv) 우선, 없으면 플랫 구조(*appsflyer*.csv) 사용."""
    subfolder = os.path.join(DATA_DIR, "appsflyer")
    if os.path.isdir(subfolder):
        df = _read_many("*.csv", subfolder)
    else:
        df = _read_many("*appsflyer*.csv")
    if df.empty:
        return df
    # 미디어소스 → 채널명 통일 (매핑에 없으면 원래 값 유지)
    df["채널"] = df["미디어소스"].map(MEDIA_SOURCE_TO_CHANNEL).fillna(df["미디어소스"])
    df = df.drop_duplicates(subset=["일", "채널", "캠페인", "그룹", "소재"], keep="last")
    # 앱스플라이어의 전환 컬럼에 _앱플 접미사
    df = df.rename(columns={
        "클릭": "클릭_앱플",
        "회원가입": "회원가입_앱플",
        "구매": "구매_앱플",
        "구매매출": "매출_앱플",
    })
    keep = ["일", "채널", "캠페인", "그룹", "소재",
            "클릭_앱플", "회원가입_앱플", "구매_앱플", "매출_앱플"]
    return df[[c for c in keep if c in df.columns]]


def build_dataset() -> pd.DataFrame:
    """채널 + 앱스플라이어 데이터를 조인하고 파생지표까지 붙인 최종 표를 반환한다."""
    ch = load_channel()
    af = load_appsflyer()
    if ch.empty and af.empty:
        return pd.DataFrame()

    if ch.empty or af.empty:
        # 한쪽만 있어도 동작하도록 처리
        merged = ch if af.empty else af
        merged["_조인상태"] = "한쪽만 있음"
    else:
        merged = ch.merge(af, on=JOIN_KEYS, how="outer", indicator="_조인상태")
        merged["_조인상태"] = merged["_조인상태"].map({
            "both": "양쪽 매칭",
            "left_only": "채널만 있음",
            "right_only": "앱플만 있음",
        })

    # 날짜 변환
    merged["일"] = pd.to_datetime(merged["일"], errors="coerce")

    # 숫자 컬럼 결측 → 0
    for c in NUMERIC_COLS:
        if c in merged.columns:
            merged[c] = pd.to_numeric(merged[c], errors="coerce").fillna(0)
        else:
            merged[c] = 0

    merged = add_metrics(merged)
    merged = merged.sort_values(JOIN_KEYS).reset_index(drop=True)
    return merged


def aggregate(df: pd.DataFrame, by) -> pd.DataFrame:
    """지정한 기준(by)으로 합산 집계하고 파생지표를 재계산한다.

    지표는 평균이 아니라 '합산값으로부터 다시 계산'해야 정확하다.
    """
    if isinstance(by, str):
        by = [by]
    agg_map = {c: "sum" for c in NUMERIC_COLS if c in df.columns}
    g = df.groupby(by, as_index=False, dropna=False).agg(agg_map)
    return add_metrics(g)


if __name__ == "__main__":
    import sys

    # 윈도우 콘솔(cp949)에서 이모지·한글 출력 깨짐 방지
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

    data = build_dataset()
    if data.empty:
        print("⚠️  data/ 폴더에 CSV가 없습니다.")
    else:
        print(f"✅ 총 {len(data):,}행")
        print(f"   기간: {data['일'].min().date()} ~ {data['일'].max().date()}")
        print(f"   채널: {', '.join(map(str, sorted(data['채널'].dropna().unique())))}")
        print(f"   조인상태: {data['_조인상태'].value_counts().to_dict()}")
        out = os.path.join(APP_DIR, "_조인결과.csv")
        data.to_csv(out, index=False, encoding="utf-8-sig")
        print(f"💾 저장: {out}")
