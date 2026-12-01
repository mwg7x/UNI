param(
    [string]$ExistingQwenPath = ''
)

$ErrorActionPreference = 'Stop'
$repoRoot = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..')).Path
Set-Location -LiteralPath $repoRoot

if (-not (Get-Command conda -ErrorAction SilentlyContinue)) {
    throw 'Miniconda/conda is missing. Install Miniconda, reopen PowerShell, and run this script again.'
}
$hasNvidiaDriver = $false
if (Get-Command nvidia-smi -ErrorAction SilentlyContinue) {
    & nvidia-smi | Out-Null
    $hasNvidiaDriver = $LASTEXITCODE -eq 0
}

$envList = (& conda env list --json | ConvertFrom-Json)
if ($LASTEXITCODE -ne 0) { throw 'Could not list Conda environments.' }
$names = @($envList.envs | ForEach-Object { Split-Path -Path $_ -Leaf })
if ('UNI' -notin $names) {
    Write-Host 'Creating the UNI Python 3.10.19 environment...'
    & conda create -n UNI python=3.10.19 pip -y
    if ($LASTEXITCODE -ne 0) { throw 'Could not create the UNI environment.' }
} else {
    Write-Host 'Reusing the existing UNI environment.'
}

$pythonVersion = (& conda run -n UNI python -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')" | Where-Object { $_ -match '^\d+\.\d+$' } | Select-Object -Last 1)
if ($LASTEXITCODE -ne 0 -or $pythonVersion -ne '3.10') {
    throw "UNI must have Python 3.10.x; found $pythonVersion. Inspect the existing environment before changing it."
}

if ($hasNvidiaDriver) {
    Write-Host 'Installing pinned CUDA PyTorch into UNI...'
    $torchIndex = 'https://download.pytorch.org/whl/cu118'
} else {
    Write-Host 'No NVIDIA CUDA driver found. Installing pinned CPU PyTorch into UNI...'
    $torchIndex = 'https://download.pytorch.org/whl/cpu'
}
& conda run -n UNI python -m pip install torch==2.7.1 --index-url $torchIndex
if ($LASTEXITCODE -ne 0) { throw 'PyTorch installation failed.' }
Write-Host 'Installing the pinned project libraries into UNI...'
& conda run -n UNI python -m pip install .
if ($LASTEXITCODE -ne 0) { throw 'Project library installation failed.' }

$cuda = (& conda run -n UNI python -c "import torch; print(torch.cuda.is_available())" | Where-Object { $_ -match '^(True|False)$' } | Select-Object -Last 1)
if ($LASTEXITCODE -ne 0 -or $cuda -notin @('True', 'False')) {
    throw 'Could not inspect the PyTorch runtime in UNI.'
}
if ($cuda -eq 'True') {
    Write-Host 'Qwen will run with CUDA.'
} else {
    Write-Host 'Qwen will run on the CPU. The same verified weights are used; responses may be much slower.'
}

$argsForPython = @('-m', 'scripts.bootstrap_new_pc')
if ($ExistingQwenPath) { $argsForPython += @('--qwen-path', $ExistingQwenPath) }
& conda run -n UNI python @argsForPython
if ($LASTEXITCODE -ne 0) { throw 'Runtime data/model setup failed. Read the error above.' }

Write-Host 'UNI is ready. Run: conda run -n UNI python -m scripts.start_test_ui --no-open'
