"""The Streamlit process talks only to the local API; it never imports model runtimes."""

import requests

from src.common.config import ROOT, APIConfig, load_config

CONFIG = load_config(ROOT / "configs/api.yaml", APIConfig)
BASE = f"http://{CONFIG.host}:{CONFIG.port}{CONFIG.base_path}"


def call(method, path, *, data=None, params=None):
    with requests.Session() as session:
        session.trust_env = False
        try:
            response = session.request(
                method, BASE + path, json=data, params=params, timeout=(3, 360)
            )
        except requests.ConnectionError as error:
            raise RuntimeError(
                "The local recommendation service is not running. Start the test screen again."
            ) from error
        except requests.Timeout as error:
            raise RuntimeError(
                "This request is taking longer than expected. Wait before trying again."
            ) from error
        if not response.ok:
            try:
                detail = response.json().get("detail")
            except ValueError:
                detail = None
            raise RuntimeError(
                detail
                if isinstance(detail, str)
                else "Check your request and filters, then try again."
            )
        return response.json()
