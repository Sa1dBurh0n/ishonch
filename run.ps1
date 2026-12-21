param([int]$Port = 8010, [switch]$Bot, [switch]$Build)
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (!(Test-Path $python)) { throw 'See README.md to install Python and the project dependencies.' }
if (!(Test-Path .env)) {
    & $python -c "import pathlib,secrets;pathlib.Path('.env').write_text('DEMO_MODE=true\nAPP_SECRET='+secrets.token_hex(32)+'\n')"
}
if ($Bot) {
    & $python -m backend.bot
    exit $LASTEXITCODE
}
if ($Build -or !(Test-Path frontend/dist/index.html)) {
    npm.cmd run build --prefix frontend
    if ($LASTEXITCODE) { throw 'Frontend build failed' }
}
Write-Host "ISHONCH http://127.0.0.1:$Port"
& $python -m uvicorn backend.main:app --host 127.0.0.1 --port $Port --no-access-log
