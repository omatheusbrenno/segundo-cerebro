@echo off
rem CLI do cerebro no Windows. Uso: bin\cerebro <comando> [opcoes]  (bin\cerebro -h)
where py >nul 2>nul
if %errorlevel%==0 (py -3 -I "%~dp0cerebrolib\cli.py" %*) else (python -I "%~dp0cerebrolib\cli.py" %*)
exit /b %errorlevel%
