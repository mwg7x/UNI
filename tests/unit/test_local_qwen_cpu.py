"""Exercise the same 4-bit Qwen loading path on a CPU without large weights."""

from unittest.mock import patch

import torch
from bitsandbytes.nn import Linear4bit
from transformers import Qwen3Config, Qwen3ForCausalLM

from src.common.io import sha256_file
from src.llm import local_qwen


def test_qwen_4bit_loads_and_generates_on_cpu(tmp_path, monkeypatch):
    config = Qwen3Config(
        vocab_size=128,
        hidden_size=64,
        intermediate_size=128,
        num_hidden_layers=2,
        num_attention_heads=4,
        num_key_value_heads=2,
        head_dim=16,
    )
    Qwen3ForCausalLM(config).save_pretrained(tmp_path)
    monkeypatch.setattr(local_qwen, "MODEL_DIR", tmp_path)
    monkeypatch.setattr(
        local_qwen,
        "MODEL_HASHES",
        {path.name: sha256_file(path) for path in tmp_path.iterdir() if path.is_file()},
    )
    monkeypatch.setattr(torch.cuda, "is_available", lambda: False)
    for key in ("HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE", "HF_HUB_DISABLE_TELEMETRY"):
        monkeypatch.setenv(key, "1")

    with patch("transformers.AutoTokenizer.from_pretrained", return_value=object()):
        parser = local_qwen.LocalQwen()
        parser.load()

    assert parser.model.device.type == "cpu"
    assert any(isinstance(layer, Linear4bit) for layer in parser.model.modules())
    output = parser.model.generate(torch.tensor([[1, 2, 3]]), max_new_tokens=2)
    assert output.shape == (1, 5)
