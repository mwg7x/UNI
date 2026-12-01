# Set up the movie recommender on a different Windows PC

This guide is for a person or AI coding agent with access to the **new PC or
laptop**. Use the environment named **`UNI`** on that PC. The original working
PC still uses its existing `subway_rl` environment; do not change it for this
transfer. Follow the checks in order and report the actual results from the
new PC.

## Where the files come from

| Item | Source on the new PC |
| --- | --- |
| App code, setup scripts, pinned configuration | [GitHub Code repository](https://github.com/Mos3ad10/UNI) |
| Final processed catalog and rating-history files | [Final dataset Release](https://github.com/Mos3ad10/UNI/releases/tag/final-dataset-2026-11-30) |
| Selected 1.1 MB LightGBM ranker weight | Separate asset in that final dataset Release |
| Qwen3-8B files | Reuse a verified local copy if present; otherwise download [Qwen/Qwen3-8B](https://huggingface.co/Qwen/Qwen3-8B) at pinned revision `b968826d9c46dd6066d109eabc6255188de91218` |

The original raw MovieLens and IMDb downloads, old models, and the owner's
private `.env` token are not in the Git checkout. The final data on GitHub is
the selected processed serving dataset. All model inference runs locally;
Hugging Face is used only to download weights if needed.

## 1. Inspect the PC before installing anything

Use Windows PowerShell in VS Code or an Anaconda PowerShell Prompt. Check:

```powershell
git --version
conda --version
Get-PSDrive -Name C
Get-CimInstance Win32_ComputerSystem | Select-Object Model, TotalPhysicalMemory
nvidia-smi
```

`nvidia-smi` may say the command is unavailable on a PC without an NVIDIA
GPU; that is allowed. The same pinned Qwen3-8B weights can run in 4-bit mode
on the CPU, but CPU responses can be much slower. Whether they fit depends
on the PC's available RAM; record the RAM amount and test on that PC. The
original PC used an RTX 4070, and a different GPU or a full CPU run has not
been tested. Plan for at least **25 GB free** if Qwen must be downloaded or
copied, plus room for the `UNI` Python environment. Install
[Git for Windows](https://git-scm.com/download/win) and
[Miniconda](https://www.anaconda.com/docs/getting-started/miniconda/install)
if missing. If `conda` is unavailable only inside VS Code, use an Anaconda
PowerShell Prompt. If the PC has little available RAM, report its specifications
before downloading the 15 GB model. Do not switch to Ollama or a cloud model.

## 2. Clone the code

Choose a folder on a drive with enough space. This example uses Documents:

```powershell
$repoRoot = Join-Path $env:USERPROFILE 'Documents\UNI'
git clone https://github.com/Mos3ad10/UNI.git $repoRoot
Set-Location -LiteralPath $repoRoot
git status --short
```

If `$repoRoot` already exists, inspect it first. Confirm `git remote -v`
points to `Mos3ad10/UNI`, preserve local edits, and use `git pull --ff-only`
only when its working tree is clean. Do not delete an existing folder.

## 3. Find an existing Qwen model if there is one

The setup checks the project's `models/base/Qwen3-8B` folder, common
Documents/Downloads folders, the standard Hugging Face cache, and
`QWEN3_8B_PATH` if set. If the model is somewhere else, note the **folder
containing** `config.json` and the five `model-*.safetensors` shards and pass
it with `-ExistingQwenPath` in the next step.

The setup verifies the pinned SHA-256 hashes before reusing any Qwen copy.
An unrelated, incomplete, or modified Qwen folder is not accepted. The
script may copy a verified existing model into this project, so the PC still
needs space for that copy. If no verified copy exists, the script downloads
the exact pinned revision from Hugging Face and verifies it afterward.

## 4. Create or reuse the `UNI` environment and install dependencies

From the cloned repository, the PowerShell setup script checks whether an
environment named `UNI` exists. If absent, it creates `UNI` with Python
3.10.19. If present, it requires Python 3.10.x and uses that environment. It
installs pinned CUDA PyTorch when an NVIDIA driver works, or pinned CPU
PyTorch otherwise. It installs the libraries in `pyproject.toml`, reports
whether Qwen will use CUDA or CPU, and then downloads any missing runtime files:

```powershell
Set-Location -LiteralPath $repoRoot
& .\scripts\setup_uni.ps1
```

If Qwen is in a custom folder, use:

```powershell
& .\scripts\setup_uni.ps1 -ExistingQwenPath 'D:\path\to\Qwen3-8B'
```

Do not create `subway_rl` on the new PC. If PowerShell blocks scripts, run
the same steps manually from `$repoRoot`:

```powershell
conda env list
conda create -n UNI python=3.10.19 pip -y
if (Get-Command nvidia-smi -ErrorAction SilentlyContinue) {
    conda run -n UNI python -m pip install torch==2.7.1 --index-url https://download.pytorch.org/whl/cu118
} else {
    conda run -n UNI python -m pip install torch==2.7.1 --index-url https://download.pytorch.org/whl/cpu
}
conda run -n UNI python -m pip install .
conda run -n UNI python -c "import torch; print(torch.cuda.is_available())"
conda run -n UNI python -m scripts.bootstrap_new_pc
```

Run `conda create` **only if `UNI` is absent**. If an existing `UNI` has the
wrong Python version, inspect and report it before changing that environment.
For a custom existing Qwen folder in the manual path, add
`--qwen-path 'D:\path\to\Qwen3-8B'` to the last command.
The CUDA check prints `True` for CUDA or `False` for CPU. On a PC expected to
have CUDA, inspect a surprising `False` with the
[official PyTorch installation guidance](https://pytorch.org/get-started/locally/).
The CPU path uses the same verified Qwen model; it may take much longer to
answer. Do not silently change the Qwen model or use a cloud substitute.

The asset setup downloads the final dataset TAR and the separate ranker file
from GitHub, verifies the dataset manifest and ranker hash, and installs them
under this clone's `data/processed/` and `models/all_ratings_ranker/`. If
Qwen is not already verified locally, it downloads the pinned Hugging Face
snapshot into `models/base/Qwen3-8B/`. It does **not** need to download the
16.6 GB complete-bundle Release.

To verify the installed files again without downloading:

```powershell
conda run -n UNI python -m scripts.bootstrap_new_pc --check-only
```

The result must show `final_dataset=True`, `ranker=True`, and
`qwen_verified=True`.

## 5. Optional TMDb token

General movie chat works without a token. Posters and verified actor/company
requests need the new user's own
[TMDb API Read Access Token](https://www.themoviedb.org/settings/api). If the
user wants those features, create a private `.env` in `$repoRoot` containing:

```text
TMDB_READ_ACCESS_TOKEN=the_new_users_token
```

Never commit, upload, or print the real token. If no token is available,
report that the TMDb-backed features were not tested.

## 6. Run and test locally

From `$repoRoot`:

```powershell
conda run -n UNI python -m scripts.start_test_ui --no-open
```

Open <http://127.0.0.1:8501> on that PC and try “Give me the top five films
in 2024.” The first request may take longer while the local Qwen model loads.
If startup fails, inspect `.cache\ui_preview\api.txt`, `ui.txt`, and
`posters.txt`. The launcher uses local ports 8000 and 8501.

For an additional code check, install the pinned test tools in `UNI` and run:

```powershell
conda run -n UNI python -m pip install pytest==9.1.1 httpx==0.28.1
conda run -n UNI python -m pytest -q
```

Report the restored paths, GPU/RAM and CUDA result, whether the final dataset,
ranker, and Qwen hashes verified, whether the app answered a request, and any
TMDb-only limitations. Do not claim success based on tests from the original
PC. Do not retrain models or delete files as part of this transfer.
