@echo off
rem Runs CC_Call with the project's own Python. No activation needed.
rem   cc_call --source loopback
rem   cc_call selftest
set "PY=%~dp0.venv\Scripts\python.exe"
if not exist "%PY%" (
  echo Project environment not found. From this folder run:
  echo   py -3.9 -m venv .venv
  echo   .venv\Scripts\pip install -r requirements.txt
  echo   .venv\Scripts\python download_model.py --zipformer
  exit /b 1
)
set PYTHONIOENCODING=utf-8
if /i "%~1"=="selftest" (
  "%PY%" -m cc_call.selftest %2
) else if /i "%~1"=="bench" (
  "%PY%" -m cc_call.bench %2 %3
) else (
  "%PY%" -m cc_call %*
)
