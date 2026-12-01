"""Serve TMDb posters on loopback; this process alone may access TMDb."""

import os

import uvicorn

from src.common.config import ROOT, APIConfig, load_config
from src.posters.service import create_app, verify_token


def main():
    config = load_config(ROOT / "configs/api.yaml", APIConfig)
    verify_token(os.environ.get("TMDB_READ_ACCESS_TOKEN", ""))
    uvicorn.run(
        create_app(), host=config.host, port=config.poster_port, workers=1, access_log=False
    )


if __name__ == "__main__":
    main()
