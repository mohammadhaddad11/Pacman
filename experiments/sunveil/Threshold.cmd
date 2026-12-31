@echo off
setlocal
cd /d "%~dp0..\.."
for %%V in (".venv\viewport-win\Scripts\python.exe" ".venv\Scripts\python.exe" "%TEMP%\relic-temple-test-venv\Scripts\python.exe") do (
    if exist "%%~V" (
        "%%~V" -c "import pygame, mazegenerator" >nul 2>&1
        if not errorlevel 1 (
            "%%~V" experiments\sunveil\threshold.py %*
            if errorlevel 1 pause
            exit /b
        )
    )
)
echo This preview needs Pygame CE and the assigned mazegenerator wheel.
pause
