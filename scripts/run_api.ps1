# Run the FastAPI backend from repo root. Uses apps/api/.venv.
$ErrorActionPreference = "Stop"
$RepoRoot = (Get-Item $PSScriptRoot).Parent.FullName
$ApiDir = Join-Path $RepoRoot "apps\api"
Set-Location $ApiDir

$VenvDir = Join-Path $ApiDir ".venv"
$Python = Join-Path $VenvDir "Scripts\python.exe"

if (-not (Test-Path $Python)) {
    Write-Host "Creating .venv in apps/api..."
    python -m venv $VenvDir
}

& $Python -m pip install -q -r requirements.txt

Write-Host "Using interpreter: $(& $Python -c 'import sys; print(sys.executable)')"
Write-Host "Pip: $(& $Python -m pip --version)"

& $Python -m uvicorn main:app --reload --port 8000
