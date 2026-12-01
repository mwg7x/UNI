"""Run the one-worker loopback-only recommendation preview API."""

from src.api.loopback import install_loopback_guard
from src.common.config import ROOT, APIConfig, load_config


def main():
    policy = install_loopback_guard()
    import uvicorn

    from src.api.app import app

    config = load_config(ROOT / "configs/api.yaml", APIConfig)
    app.state.network_policy = policy
    uvicorn.run(app, host=config.host, port=config.port, workers=1, access_log=False)


if __name__ == "__main__":
    main()
