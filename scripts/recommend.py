"""Run the course cascade without starting the local web interface."""

import argparse
import json

from src.api.preview_schemas import PreviewRequest
from src.common.config import ROOT, DataConfig, load_config
from src.data.engine import connect
from src.service.course_loader import load_cascade


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--user-id", type=int)
    parser.add_argument("--timestamp", type=int, required=True)
    parser.add_argument("--query")
    parser.add_argument("--limit", type=int, default=10)
    parser.add_argument("--year-min", type=int)
    parser.add_argument("--year-max", type=int)
    parser.add_argument("--runtime-max", type=int)
    parser.add_argument("--include-estimated-runtime", action="store_true")
    parser.add_argument("--imdb-min", type=float)
    parser.add_argument("--genre", action="append", default=[])
    parser.add_argument("--offline", action="store_true", required=True)
    args = parser.parse_args()
    from src.common.offline import disable_network

    guard = disable_network()
    request = PreviewRequest(
        user_id=args.user_id,
        timestamp=args.timestamp,
        query=args.query,
        limit=args.limit,
        include_estimated_runtime=args.include_estimated_runtime,
        constraints={
            "year_min": args.year_min,
            "year_max": args.year_max,
            "runtime_max": args.runtime_max,
            "imdb_min": args.imdb_min,
            "genres_all": args.genre,
        },
    )
    with connect(load_config(ROOT / "configs/data.yaml", DataConfig)) as con:
        panel = load_cascade("full", con).recommend(request)
    print(json.dumps({**panel.model_dump(), "network_guard": guard}, indent=2))


if __name__ == "__main__":
    main()
