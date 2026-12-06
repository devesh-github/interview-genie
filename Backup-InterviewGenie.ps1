$ErrorActionPreference = "Stop"

$python = Join-Path $PSScriptRoot "backend\.venv\Scripts\python.exe"

if (-not (Test-Path $python)) {
    throw "Backend virtual environment not found."
}

& $python "$PSScriptRoot\scripts\database_tools.py" backup

if ($LASTEXITCODE -ne 0) {
    throw "Database backup failed."
}
