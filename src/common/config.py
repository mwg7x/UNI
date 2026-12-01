"""Paths and local service settings for the retained cascade."""

import os
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field

ROOT = Path(__file__).resolve().parents[2]


def runtime_identity():
    backend = os.environ.get("UNI_LLM_BACKEND", "ollama")
    return {
        "project_root": str(ROOT.resolve()),
        "llm_backend": backend,
        "llm_model": os.environ.get("OLLAMA_MODEL", "qwen3:4b")
        if backend == "ollama"
        else "Qwen3-8B",
    }


def project_path(value: str) -> Path:
    path = (ROOT / value).resolve()
    if not path.is_relative_to(ROOT):
        raise ValueError(f"Path must stay within the project: {value}")
    return path


class StrictConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")


class DataConfig(StrictConfig):
    duckdb_memory_limit: str = "2GB"
    duckdb_threads: int = Field(default=4, ge=1, le=8)
    duckdb_temp_dir: str = ".cache/duckdb"
    duckdb_max_temp_size: str = "12GB"


class APIConfig(StrictConfig):
    host: Literal["127.0.0.1"] = "127.0.0.1"
    port: int = Field(default=8000, ge=1024, le=65535)
    workers: Literal[1] = 1
    base_path: Literal["/api/v1"] = "/api/v1"
    streamlit_port: int = Field(default=8501, ge=1024, le=65535)
    poster_port: int = Field(default=8001, ge=1024, le=65535)


class CascadeConfig(StrictConfig):
    content_weight_no_text: float = Field(ge=0, le=1)
    content_weight_with_text: float = Field(ge=0, le=1)


class RankerConfig(StrictConfig):
    model_path: str
    model_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    selection_path: str = "reports/evidence/all_ratings_ranker_selection.json"
    selection_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    test_path: str = "reports/evidence/all_ratings_ranker_test.json"
    test_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    selected_pool: Literal["selected_content"]
    lightgbm_version: Literal["4.6.0"]


def load_config(path: str | Path, schema: type[StrictConfig]):
    with Path(path).open(encoding="utf-8") as stream:
        return schema.model_validate(yaml.safe_load(stream))
