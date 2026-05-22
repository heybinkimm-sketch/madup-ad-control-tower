@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo.
echo  ============================================
echo    매드업 광고 Control Tower
echo  ============================================
echo.
python -c "import streamlit" 2>nul
if errorlevel 1 (
    echo  최초 1회 패키지 설치 중... 잠시만 기다려주세요.
    python -m pip install -r requirements.txt
    echo.
)
python -c "import yaml" 2>nul
if errorlevel 1 (
    echo  pyyaml 설치 중...
    python -m pip install pyyaml
    echo.
)
echo  브라우저가 자동으로 열립니다.
echo  대시보드를 끄려면 이 검은 창을 닫으세요.
echo.
set STREAMLIT_BROWSER_GATHER_USAGE_STATS=false
python -m streamlit run control_tower.py --server.port 8503
pause
