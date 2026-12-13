Set-Location -LiteralPath (Split-Path $PSScriptRoot)
foreach ($command in 'train-router','evaluate-routers','evaluate-cache','benchmark','test-failures','generate-report') {
    .\.venv\Scripts\python.exe -m cli.main $command
    if ($LASTEXITCODE) { throw "$command failed" }
}
