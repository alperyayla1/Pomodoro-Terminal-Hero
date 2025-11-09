@echo off
echo ========================================
echo    Study Grind RPG - Starting...
echo ========================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH!
    echo.
    echo Please install Python 3.7 or higher from:
    echo https://www.python.org/downloads/
    echo.
    echo Make sure to check "Add Python to PATH" during installation!
    pause
    exit /b 1
)

REM Install requirements if needed
echo Checking dependencies...
python -m pip install -q -r requirements.txt

echo.
echo Starting game...
echo.

REM Run the game
python study_grind_rpg.py

REM If game exits, pause so user can see any error messages
if errorlevel 1 (
    echo.
    echo Game exited with an error.
    pause
)
