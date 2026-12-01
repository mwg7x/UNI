"""Load the cascade bundle and verified local all-ratings ranker."""

import json

from src.common.config import ROOT, CascadeConfig, RankerConfig, load_config, project_path
from src.common.io import sha256_file
from src.data.cascade_catalog import serving_bundle
from src.recommenders.all_ratings_features import FEATURES, POOLS
from src.recommenders.course_cascade import CourseCascade


def load_cascade(mode, con, *, ranker=True):
    if mode != "full":
        raise ValueError("The retained cascade bundle is full-catalog only")
    directory = serving_bundle()
    ranking = load_config(ROOT / "configs/cascade.yaml", CascadeConfig)
    cascade = CourseCascade(
        directory / "movie_catalog.parquet",
        directory,
        con,
        content_weight_no_text=ranking.content_weight_no_text,
        content_weight_with_text=ranking.content_weight_with_text,
    )
    if ranker:
        import lightgbm as lgb

        config = load_config(ROOT / "configs/all_ratings_ranker.yaml", RankerConfig)
        selection_path = project_path(config.selection_path)
        test_path = project_path(config.test_path)
        model_path = project_path(config.model_path)
        evidence_dir = ROOT / "reports/evidence"
        if not selection_path.is_relative_to(evidence_dir) or not test_path.is_relative_to(
            evidence_dir
        ):
            raise ValueError("Ranker receipts must be in reports/evidence")
        if (
            sha256_file(selection_path) != config.selection_sha256
            or sha256_file(test_path) != config.test_sha256
            or sha256_file(model_path) != config.model_sha256
        ):
            raise ValueError("All-ratings ranker provenance or weights changed")
        selection = json.loads(selection_path.read_text(encoding="utf-8"))
        test = json.loads(test_path.read_text(encoding="utf-8"))
        if (
            selection["selected_pool"] != config.selected_pool
            or selection["status"] != "VALIDATION_IMPROVEMENT"
            or selection["model_sha256"] != config.model_sha256
            or selection["lightgbm_version"] != config.lightgbm_version
            or test["selected_pool"] != config.selected_pool
            or test.get("selection_sha256_before_test", test.get("validation_sha256_before_test"))
            != config.selection_sha256
            or config.selected_pool not in POOLS
            or lgb.__version__ != config.lightgbm_version
        ):
            raise ValueError("All-ratings ranker selection is inconsistent")
        booster = lgb.Booster(model_file=str(model_path))
        if booster.feature_name() != list(FEATURES):
            raise ValueError("All-ratings ranker feature schema changed")
        cascade.ranker = booster
        cascade.ranker_pool = config.selected_pool
    return cascade
