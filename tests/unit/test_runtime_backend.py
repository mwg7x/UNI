"""The selected local backend must be explicit and must never silently fall back."""

import pytest

from src.api import preview_runtime
from src.llm.ollama import OllamaQwen


def test_runtime_defaults_to_ollama(monkeypatch):
    monkeypatch.delenv("UNI_LLM_BACKEND", raising=False)
    monkeypatch.setattr(preview_runtime, "chat", lambda _runtime, model, _request: model)
    model = preview_runtime.PreviewRuntime().chat(None)
    assert isinstance(model, OllamaQwen)


def test_runtime_rejects_unknown_backend(monkeypatch):
    monkeypatch.setenv("UNI_LLM_BACKEND", "olama")
    monkeypatch.setattr(preview_runtime, "chat", lambda *_args: None)
    with pytest.raises(RuntimeError, match="UNI_LLM_BACKEND"):
        preview_runtime.PreviewRuntime().chat(None)
