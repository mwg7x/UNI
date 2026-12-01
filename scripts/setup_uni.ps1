param(
    [ValidateSet('ollama', 'local_qwen')]
    [string]$Backend = 'ollama',
    [string]$ExistingQwenPath = ''
)
$ErrorActionPreference = 'Stop'
$repoRoot = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..')).Path
Set-Location -LiteralPath $repoRoot
if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
    throw 'Install uv first. See SETUP_ON_ANOTHER_PC.md.'
}
$env:UV_PROJECT_ENVIRONMENT = Join-Path $repoRoot 'UNI'
& uv python install 3.10.19
if ($LASTEXITCODE -ne 0) { throw 'Python installation failed.' }
& uv sync --locked
if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed.' }
$pythonPath = Join-Path $repoRoot 'UNI\Scripts\python.exe'
$bootstrapArgs = @('-m', 'scripts.bootstrap_new_pc', '--backend', $Backend)
if ($ExistingQwenPath) {
    if ($Backend -ne 'local_qwen') { throw 'ExistingQwenPath requires -Backend local_qwen.' }
    $bootstrapArgs += @('--qwen-path', $ExistingQwenPath)
}
& $pythonPath @bootstrapArgs
if ($LASTEXITCODE -ne 0) { throw 'Asset installation or verification failed.' }
if ($Backend -eq 'ollama') {
    if (-not (Get-Command ollama -ErrorAction SilentlyContinue)) {
        throw 'Install and start Ollama, then run: ollama pull qwen3:4b'
    }
    & ollama pull qwen3:4b
    if ($LASTEXITCODE -ne 0) { throw 'Could not pull qwen3:4b. Start Ollama and retry.' }
    Write-Host 'Ready. Run: powershell -ExecutionPolicy Bypass -File .\Run-Ollama.ps1'
} else {
    Write-Host "Set UNI_LLM_BACKEND=local_qwen before using the Python launcher."
}
