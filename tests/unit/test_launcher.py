"""A launch must never silently reuse a different checkout or language backend."""

import pytest

from scripts import start_test_ui as launcher
from src.common.config import ROOT


def matching_health():
    return {
        "app": "movie-recommender-test-preview",
        "project_root": str(ROOT.resolve()),
        "llm_backend": "ollama",
        "llm_model": "qwen3:4b",
    }


@pytest.mark.parametrize(
    "field,value",
    [
        ("llm_backend", "local_qwen"),
        ("llm_model", "qwen3:8b"),
        ("project_root", "C:/another/checkout"),
    ],
)
def test_rejects_existing_api_with_different_runtime(monkeypatch, field, value):
    monkeypatch.setenv("UNI_LLM_BACKEND", "ollama")
    monkeypatch.setenv("OLLAMA_MODEL", "qwen3:4b")
    monkeypatch.setattr(launcher, "owns", lambda *_args: True)
    health = matching_health()
    health[field] = value
    with pytest.raises(RuntimeError, match="different"):
        launcher.validate_existing_api(health, {"api_pid": 123})


def test_accepts_only_owned_matching_api(monkeypatch):
    monkeypatch.setenv("UNI_LLM_BACKEND", "ollama")
    monkeypatch.setenv("OLLAMA_MODEL", "qwen3:4b")
    monkeypatch.setattr(launcher, "owns", lambda *_args: True)
    launcher.validate_existing_api(matching_health(), {"api_pid": 123})
    monkeypatch.setattr(launcher, "owns", lambda *_args: False)
    with pytest.raises(RuntimeError, match="owned"):
        launcher.validate_existing_api(matching_health(), {"api_pid": 123})
