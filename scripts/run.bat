@echo off
REM Start Paper Assistant on Windows.
REM   scripts\run.bat          open on this computer only  (http://localhost:8501)
REM   scripts\run.bat --lan    also reachable from your phone/tablet on the same Wi-Fi
cd /d "%~dp0\.."
where py >nul 2>nul && (set PY=py -3) || (set PY=python)
if not exist .venv\Scripts\python.exe %PY% -m venv .venv
call .venv\Scripts\activate.bat
python -m pip install --quiet --upgrade pip
python -m pip install --quiet -r requirements.txt
set ARGS=--server.port 8501
if /i "%~1"=="--lan" (
  set ARGS=%ARGS% --server.address 0.0.0.0
  echo Open on your phone ^(same Wi-Fi^): http://YOUR-PC-IP:8501   ^(find it with: ipconfig^)
  echo Only do this on a network you trust. Press Ctrl+C to stop.
)
python -m streamlit run app.py %ARGS%
