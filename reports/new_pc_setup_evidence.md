# New-PC `UNI` setup evidence — 30 November 2026

## Scope

The transfer guide and `scripts/setup_uni.ps1` set up a receiving Windows PC.
They create or reuse Conda `UNI` with Python 3.10, install the project's pinned
CUDA PyTorch and Python dependencies, check CUDA, then invoke
`scripts.bootstrap_new_pc`. The bootstrap fetches the selected final processed
dataset and 1,128,299-byte LightGBM ranker from the public GitHub dataset
Release. It verifies the dataset manifest and the ranker SHA-256. It reuses a
locally hash-verified Qwen3-8B copy or downloads the pinned Hugging Face
revision and verifies its file hashes. It does not use cloud inference.

The original PC's `subway_rl` environment was used only to check the code.
No `UNI` environment was created there.

## Checks on the original PC's clean Git checkout

| Command or check | Result |
| --- | --- |
| `conda run -n subway_rl python -m scripts.bootstrap_new_pc --check-only` | `final_dataset=True`, `ranker=True`, `qwen_verified=True`; revision `b968826d9c46dd6066d109eabc6255188de91218` |
| `conda run -n subway_rl python -m scripts.bootstrap_new_pc` | Reused verified final dataset, ranker and Qwen; no large transfer |
| `conda run -n subway_rl python -m pytest -q tests\unit\test_bootstrap_new_pc.py` | 3 passed, including corrupted-manifest rejection, existing-Qwen reuse, and simulated pinned download |
| `conda run -n subway_rl python -m pytest -q` | 53 passed; one pre-existing Starlette deprecation warning |
| `conda run -n subway_rl python -m ruff check scripts\bootstrap_new_pc.py scripts\download_full_release.py tests\unit\test_bootstrap_new_pc.py` | Passed |
| PowerShell parser for `scripts/setup_uni.ps1` | No syntax errors |
| GitHub public final-dataset Release asset inspection | Dataset TAR and SHA256SUMS available; separate ranker asset reports 1,128,299 bytes and SHA-256 `32ca5ec2cd5744a1cf2cd8bccc6852869646751ac7433b6731930df22d796031` |

The original full-bundle Release remains available as a fallback. The final
dataset TAR is data-only; the ranker is a separate asset in the same Release.
Source code, not data or weights, remains in the Git tree.

## Not yet verified

No actual `UNI` creation, fresh Hugging Face download, CUDA test on another
GPU, or application launch on the friend's PC was performed. The receiving
agent must run `SETUP_ON_ANOTHER_PC.md`, record the checks from that PC, and
report any missing driver, storage, network, or optional TMDb token.
