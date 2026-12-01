# CPU-capable new-PC transfer — 30 November 2026

The receiving PC may have no NVIDIA GPU. The installer now selects the
official PyTorch 2.7.1 CPU wheel in that case. `LocalQwen` still verifies the
same pinned Qwen3-8B file hashes, then loads that snapshot using bitsandbytes
NF4 4-bit quantization on CPU. The CUDA loading path remains selected when
`torch.cuda.is_available()` is true. The cascade dataset and selected LightGBM
ranker are unchanged.

## Checks on the original PC

| Check | Result |
| --- | --- |
| Small Qwen3 config and saved weights, loaded with Transformers 5.5.3, bitsandbytes 0.49.2 and PyTorch 2.7.1 on CPU in NF4 4-bit mode | Generated two tokens on CPU |
| `conda run -n subway_rl python -m pytest -q tests\unit\test_local_qwen_cpu.py tests\unit\test_bootstrap_new_pc.py` | 4 passed |
| PowerShell parser for `scripts/setup_uni.ps1` | No syntax errors |
| `conda run -n subway_rl python -m pytest -q` | 54 passed; one existing Starlette deprecation warning |
| `conda run -n subway_rl python -m ruff check src\llm\local_qwen.py tests\unit\test_local_qwen_cpu.py` | Passed |
| `conda run -n subway_rl python -m ruff format --check src\llm\local_qwen.py tests\unit\test_local_qwen_cpu.py` | Passed |

The test used a tiny model to exercise actual CPU quantization and generation
without occupying many gigabytes of RAM. It does not prove the full 8B model
will fit or be responsive on an unknown PC. The original PC had 16.9 GB total
RAM and only 2.9 GB available during development, so a full CPU load was not
safe to attempt there. The receiving agent should record that PC's RAM, CPU,
installation result, actual Qwen load and one chat response time. If the model
does not fit, report the hardware limitation instead of silently replacing
the pinned model.
