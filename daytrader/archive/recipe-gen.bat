@echo off
REM Launcher script for Minecraft Recipe Generator (Windows)

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo Error: Python is required but not installed.
    echo Please install Python 3.6 or higher from https://python.org
    pause
    exit /b 1
)

REM Check if recipe_generator.py exists
if not exist "recipe_generator.py" (
    echo Error: recipe_generator.py not found.
    echo Please make sure you're running this from the correct directory.
    pause
    exit /b 1
)

REM Run the generator
python recipe_generator.py %*

REM Pause if double-clicked
if "%0"=="%~dpnx0" pause