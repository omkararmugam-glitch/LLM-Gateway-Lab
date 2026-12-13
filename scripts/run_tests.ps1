Set-Location -LiteralPath (Split-Path $PSScriptRoot)
.\.venv\Scripts\python.exe -m scripts.scan
if ($LASTEXITCODE) { throw 'Scan failed' }
.\.venv\Scripts\ruff.exe check .
if ($LASTEXITCODE) { throw 'Ruff failed' }
.\.venv\Scripts\python.exe -m scripts.check_repository
if ($LASTEXITCODE) { throw 'Integrity check failed' }
.\.venv\Scripts\python.exe -m pytest -q
if ($LASTEXITCODE) { throw 'Tests failed' }
