"""Run Streamlit with loopback-only networking and no model imports."""

import os
import sys

from src.api.loopback import install_loopback_guard
from src.common.config import ROOT, APIConfig, load_config


def main():
    install_loopback_guard()
    os.environ["STREAMLIT_BROWSER_GATHER_USAGE_STATS"] = "false"
    from streamlit.web import cli

    config = load_config(ROOT / "configs/api.yaml", APIConfig)
    sys.argv = [
        "streamlit",
        "run",
        str(ROOT / "src/ui/streamlit_app.py"),
        f"--server.address={config.host}",
        f"--server.port={config.streamlit_port}",
        "--server.headless=true",
        "--browser.gatherUsageStats=false",
    ]
    raise SystemExit(cli.main())


if __name__ == "__main__":
    main()
