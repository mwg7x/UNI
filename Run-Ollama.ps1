$launcherArgs = $args
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$env:UNI_LLM_BACKEND = 'ollama'
$env:OLLAMA_MODEL = 'qwen3:4b'
$pythonPath = Join-Path $PSScriptRoot 'UNI\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $pythonPath)) {
    throw 'UNI environment missing. Follow SETUP_ON_ANOTHER_PC.md first.'
}
& $pythonPath -m scripts.start_test_ui @launcherArgs
if ($LASTEXITCODE -ne 0) { throw 'Startup failed. Check .cache/ui_preview logs.' }
