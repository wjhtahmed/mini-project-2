@echo off
setlocal
title AI Code Review and Bug Detection System
set "PROJECT_ROOT=%~dp0"
cd /d "%PROJECT_ROOT%"
set "VENV_PYTHON=%PROJECT_ROOT%venv\Scripts\python.exe"

echo ======================================================================
echo    AI Code Review and Bug Detection System
echo ======================================================================

if not exist "%VENV_PYTHON%" (
    echo Creating the Python environment...
    where py >nul 2>nul
    if not errorlevel 1 (
        py -3 -m venv "%PROJECT_ROOT%venv"
    ) else (
        where python >nul 2>nul
        if errorlevel 1 (
            echo Python was not found. Install Python 3 and run this file again.
            pause
            exit /b 1
        )
        python -m venv "%PROJECT_ROOT%venv"
    )
    if errorlevel 1 (
        echo Could not create the Python environment.
        pause
        exit /b 1
    )
)

echo Checking required packages...
"%VENV_PYTHON%" -c "import fastapi, uvicorn, multipart, httpx, pydantic, jinja2" >nul 2>nul
if errorlevel 1 (
    echo Installing required packages. This may take a few minutes...
    "%VENV_PYTHON%" -m pip install -r "%PROJECT_ROOT%requirements.txt"
    if errorlevel 1 (
        echo Package installation failed. Check your internet connection and try again.
        pause
        exit /b 1
    )
)

set "PYTHONPATH=%PROJECT_ROOT%"
set "PROJECT_ROOT=%PROJECT_ROOT%"
set "OPEN_BROWSER=1"
echo Starting the server. Your browser will open automatically...
"%VENV_PYTHON%" "%PROJECT_ROOT%run_server.py"

if errorlevel 1 (
    echo The server stopped because of an error.
    pause
)
