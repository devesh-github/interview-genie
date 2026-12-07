param(
    [ValidateRange(1024,65535)]
    [int]$Port = 8001,
    [switch]$Build,
    [switch]$AllowRegistration
)

$ErrorActionPreference = "Stop"
if (Test-Path Env:IG_DATABASE_URL) {
    throw "Local startup only. Clear IG_DATABASE_URL before starting."
}
$root = $PSScriptRoot
$python = Join-Path $root "backend\.venv\Scripts\python.exe"

if (-not (Test-Path $python)) {
    throw "Backend virtual environment not found."
}

if (Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue) {
    throw "Port $Port is already in use. Stop the existing server."
}

if ($Build -or -not (Test-Path "$root\frontend\dist\index.html")) {

    Push-Location "$root\frontend"

    try {
        npm ci

        if ($LASTEXITCODE -ne 0) {
            throw "Frontend dependency installation failed."
        }

        npm run build

        if ($LASTEXITCODE -ne 0) {
            throw "Frontend build failed."
        }
    }
    finally {
        Pop-Location
    }
}

$env:IG_SERVE_FRONTEND = "1"
$env:IG_FRONTEND_ORIGIN = "http://localhost:$Port"
$env:IG_SECURE_COOKIE = "0"
$env:IG_ENFORCE_QUOTA = "1"
$env:IG_AI_USER_DAILY = "6"
$env:IG_AI_GLOBAL_DAILY = "12"
$env:IG_PRODUCTION = "0"

$env:IG_ALLOW_REGISTRATION = "0"

if ($AllowRegistration) {
    $env:IG_ALLOW_REGISTRATION = "1"
}

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "       InterviewGenie v1.0.0" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Application: http://localhost:$Port"
Write-Host "API docs:    http://localhost:$Port/docs"
Write-Host "Daily AI limit: 6 per account"
Write-Host "Global AI limit: 12"
Write-Host "Registration: $env:IG_ALLOW_REGISTRATION"
Write-Host "Press Ctrl+C to stop the application."
Write-Host ""

Push-Location "$root\backend"

try {
    & $python -m uvicorn app.main:app `
        --host 127.0.0.1 `
        --port $Port `
        --workers 1

    if ($LASTEXITCODE -ne 0) {
        throw "Application exited with an error."
    }
}
finally {
    Pop-Location
}
