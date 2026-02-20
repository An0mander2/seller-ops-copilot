# Run the API using the venv's Python (ensures sentence_transformers and deps are found)
$ApiDir = $PSScriptRoot
$Python = Join-Path $ApiDir ".venv\Scripts\python.exe"
if (-not (Test-Path $Python)) {
    Write-Error "Venv not found. Create it: cd $ApiDir; python -m venv .venv; .\.venv\Scripts\pip install -r requirements.txt"
    exit 1
}
Set-Location $ApiDir
& $Python -m uvicorn main:app --reload
