@echo off
title Setup Apex Institute Management System
echo ========================================================
echo   Setting up Apex Institute Management on this PC...
echo ========================================================
echo.
echo Step 1: Checking Python...
python --version
if %errorlevel% neq 0 (
    echo [ERROR] Python is not installed or not in PATH!
    echo Please install Python from https://www.python.org/
    echo Make sure to check "Add Python to PATH" during installation.
    pause
    exit /b
)

echo.
echo Step 2: Installing required dependencies (Flask, openpyxl)...
python -m pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo [WARNING] Failed to install packages via requirements.txt. Retrying...
    python -m pip install flask openpyxl
)

echo.
echo ========================================================
echo   Setup Complete!
echo   Launching Institute Management System...
echo ========================================================
echo.
python app.py
pause
