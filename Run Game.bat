@echo off
setlocal
cd /d "%~dp0"
for %%V in (".venv\Scripts\python.exe" ".venv\viewport-win\Scripts\python.exe") do (
    if exist "%%~V" (
        "%%~V" -c "import pygame, mazegenerator" >nul 2>&1
        if not errorlevel 1 (
            "%%~V" pac-man.py config.json
            if errorlevel 1 pause
            exit /b
        )
    )
)
echo A Windows project virtual environment with pygame-ce and the assigned maze wheel is required.
echo See the README installation steps.
pause
exit /b 1
