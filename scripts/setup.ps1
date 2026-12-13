$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath (Split-Path $PSScriptRoot)
if (!(Test-Path .venv\Scripts\python.exe)) {
    python -m venv .venv
    if ($LASTEXITCODE) { throw 'venv creation failed' }
}
$python = '.\.venv\Scripts\python.exe'
& $python -m ensurepip
& $python -m pip install -r requirements-dev.txt
if ($LASTEXITCODE) { throw 'Dependency installation failed' }
& $python -m ipykernel install --sys-prefix --name llm-gateway --display-name 'LLM Gateway Lab'
if ($LASTEXITCODE) { throw 'Kernel registration failed' }
foreach ($module in 'scripts.init','scripts.check_repository','evaluation.train_router') {
    & $python -m $module
    if ($LASTEXITCODE) { throw "$module failed" }
}
