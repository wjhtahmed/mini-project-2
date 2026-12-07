# PowerShell Startup Script for AI Code Reviewer
$ErrorActionPreference = "Stop"

$PROJECT_ROOT = $PSScriptRoot
Set-Location -Path $PROJECT_ROOT
Write-Host "======================================================================" -ForegroundColor Cyan
Write-Host "   Starting AI Code Review and Bug Detection System (Port 8000)" -ForegroundColor Green
Write-Host "======================================================================" -ForegroundColor Cyan

$env:PYTHONPATH = $PROJECT_ROOT
$env:PROJECT_ROOT = $PROJECT_ROOT
& "$PROJECT_ROOT\venv\Scripts\python.exe" "$PROJECT_ROOT\run_server.py"
