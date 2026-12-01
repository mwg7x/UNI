"""Start or reopen the local API and movie test screen in the existing environment."""

import argparse
import json
import os
import socket
import subprocess
import sys
import time
import webbrowser

import psutil
import requests

from src.common.config import ROOT, APIConfig, load_config, runtime_identity

CONFIG = load_config(ROOT / "configs/api.yaml", APIConfig)
URL = f"http://{CONFIG.host}:{CONFIG.streamlit_port}"
HEALTH = f"http://{CONFIG.host}:{CONFIG.port}{CONFIG.base_path}/health"
POSTER_HEALTH = f"http://{CONFIG.host}:{CONFIG.poster_port}/health"
DIRECTORY = ROOT / ".cache/ui_preview"


def free(port):
    with socket.socket() as sock:
        return sock.connect_ex(("127.0.0.1", port)) != 0


def get(url):
    with requests.Session() as session:
        session.trust_env = False
        return session.get(url, timeout=2)


def poster_token():
    token = os.environ.get("TMDB_READ_ACCESS_TOKEN", "").strip()
    if token:
        return token
    settings = ROOT / ".env"
    if settings.is_file():
        for line in settings.read_text(encoding="utf-8").splitlines():
            if line.startswith("TMDB_READ_ACCESS_TOKEN="):
                return line.partition("=")[2].strip().strip('"').strip("'")
    return ""


def start(module, name, *, token=""):
    env = {
        **os.environ,
        "PYTHONPATH": str(ROOT),
        "HF_HUB_OFFLINE": "1",
        "TRANSFORMERS_OFFLINE": "1",
        "HF_HUB_DISABLE_TELEMETRY": "1",
        "STREAMLIT_BROWSER_GATHER_USAGE_STATS": "false",
    }
    env.pop("TMDB_READ_ACCESS_TOKEN", None)
    if name == "posters":
        env["TMDB_READ_ACCESS_TOKEN"] = token
    log = (DIRECTORY / f"{name}.txt").open("a", encoding="utf-8")
    process = subprocess.Popen(
        [sys.executable, "-m", module],
        cwd=ROOT,
        env=env,
        stdout=log,
        stderr=subprocess.STDOUT,
        creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
    )
    log.close()
    return process


def owns(pid, module):
    if not pid:
        return False
    try:
        process = psutil.Process(pid)
        return process.cwd().casefold() == str(ROOT).casefold() and process.cmdline()[1:] == [
            "-m",
            module,
        ]
    except (psutil.Error, IndexError):
        return False


def validate_existing_api(health, prior):
    if health.get("app") != "movie-recommender-test-preview":
        raise RuntimeError("The API port is occupied by a different app.")
    if any(health.get(key) != value for key, value in runtime_identity().items()):
        raise RuntimeError(
            "The API port is running a different project/backend/model. "
            "Stop that project's services before restarting."
        )
    if not owns(prior.get("api_pid"), "scripts.serve_preview_api"):
        raise RuntimeError("The API process is not owned by this launcher. Check its port owner.")


def wait(url, process, *, json_ready=False):
    deadline = time.monotonic() + 90
    while time.monotonic() < deadline:
        if process is not None and process.poll() is not None:
            raise RuntimeError(f"The service stopped. See {DIRECTORY} for its log.")
        try:
            response = get(url)
            if response.ok and (not json_ready or response.json().get("ready")):
                return
        except requests.RequestException:
            pass
        time.sleep(0.5)
    raise RuntimeError("The test screen did not become ready. Check its local logs.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--no-open", action="store_true")
    args = parser.parse_args()
    backend = os.environ.get("UNI_LLM_BACKEND", "ollama")
    if backend == "ollama":
        from src.llm.ollama import check_ollama

        print(json.dumps({"backend": backend, **check_ollama()}), flush=True)
    elif backend != "local_qwen":
        raise RuntimeError("Unknown UNI_LLM_BACKEND. Use 'ollama' or 'local_qwen'.")
    DIRECTORY.mkdir(parents=True, exist_ok=True)
    marker = DIRECTORY / "processes.json"
    prior = json.loads(marker.read_text(encoding="utf-8")) if marker.exists() else {}
    api = ui = posters = None
    if free(CONFIG.port):
        api = start("scripts.serve_preview_api", "api")
    else:
        health = get(HEALTH).json()
        validate_existing_api(health, prior)
    wait(HEALTH, api, json_ready=True)
    token = poster_token()
    if token:
        if free(CONFIG.poster_port):
            posters = start("scripts.serve_posters", "posters", token=token)
        elif not owns(prior.get("poster_pid"), "scripts.serve_posters"):
            raise RuntimeError("The poster port is occupied by another app.")
        wait(POSTER_HEALTH, posters, json_ready=True)
    if free(CONFIG.streamlit_port):
        ui = start("scripts.serve_preview_ui", "ui")
    elif not owns(prior.get("ui_pid"), "scripts.serve_preview_ui"):
        raise RuntimeError("Port 8501 is occupied by another app.")
    wait(URL + "/_stcore/health", ui)
    result = {
        "url": URL,
        "api_pid": api.pid if api else prior.get("api_pid"),
        "ui_pid": ui.pid if ui else prior.get("ui_pid"),
        "poster_pid": posters.pid if posters else prior.get("poster_pid"),
        "posters_enabled": bool(token),
    }
    marker.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    if not args.no_open:
        webbrowser.open(URL)


if __name__ == "__main__":
    main()
