import json

import numpy as np
import pandas as pd
import pytest
import yaml

from batch_ml.core import (DEFAULT_CONFIG, approve, candidate, config_from, digest,
                           generate, identifier, read_json, score, train, validate_data)


@pytest.fixture
def experiment(tmp_path):
    config = tmp_path / "config.yaml"
    config.write_text(yaml.safe_dump(DEFAULT_CONFIG))
    source = tmp_path / "train.parquet"
    generate(source, 1000, 42)
    return tmp_path, config, source


def test_training_reproducibility_and_pinned_scoring(experiment):
    root, config, source = experiment
    first = train(source, config, root, "first")
    second = train(source, config, root, "second")
    assert first["model_sha256"] == second["model_sha256"]
    assert first["metrics_sha256"] == second["metrics_sha256"]
    assert first["input_sha256"] == digest(source)
    metrics = read_json(root / "runs/first/metrics.json")
    assert metrics["train_rows"] == 750 and metrics["test_rows"] == 250
    assert metrics["roc_auc"] >= 0.65
    scoring = root / "unlabeled.parquet"
    generate(scoring, 300, 43, unlabeled=True)
    with pytest.raises(FileNotFoundError):
        score(scoring, root, "first", "unapproved")
    assert not (root / "scores/unapproved").exists()
    approve(root, "first", "test-reviewer")
    a = score(scoring, root, "first", "score-a")
    b = score(scoring, root, "first", "score-b")
    assert a["output_sha256"] == b["output_sha256"]
    result = pd.read_parquet(root / "scores/score-a/predictions.parquet")
    assert len(result) == 300 and result.prediction_probability.between(0, 1).all()
    assert set(result.columns) == {"customer_id", "prediction", "prediction_probability"}
    with pytest.raises(FileExistsError):
        score(scoring, root, "first", "score-a")
    assert digest(root / "scores/score-a/predictions.parquet") == a["output_sha256"]
    with pytest.raises(FileExistsError):
        train(source, config, root, "first")
    with pytest.raises(FileExistsError):
        approve(root, "first", "another-reviewer")


def test_failed_gate_cannot_be_approved(experiment):
    root, config, source = experiment
    settings = DEFAULT_CONFIG | {"min_roc_auc": 1.0}
    config.write_text(yaml.safe_dump(settings))
    with pytest.raises(ValueError, match="Quality gate"):
        train(source, config, root, "bad")
    assert read_json(root / "runs/bad/manifest.json")["status"] == "rejected"
    with pytest.raises(ValueError, match="eligible"):
        approve(root, "bad", "reviewer")


@pytest.mark.parametrize("filename", ["model.json", "metrics.json", "manifest.json"])
def test_tampering_is_rejected(experiment, filename):
    root, config, source = experiment
    train(source, config, root, "model")
    approve(root, "model", "reviewer")
    path = root / "runs/model" / filename
    value = json.loads(path.read_text())
    value["tampered"] = True
    path.write_text(json.dumps(value))
    scoring = root / "score.parquet"
    generate(scoring, 50, 43, True)
    with pytest.raises(ValueError, match="Integrity|Approval"):
        score(scoring, root, "model", "blocked")


@pytest.mark.parametrize("mutation", ["duplicate", "missing", "nan", "inf", "range", "labels", "single-class", "tiny", "extra", "fractional-binary", "empty-id"])
def test_invalid_training_data(experiment, mutation):
    _, _, source = experiment
    data = pd.read_parquet(source)
    if mutation == "duplicate": data.loc[1, "customer_id"] = data.loc[0, "customer_id"]
    if mutation == "missing": data = data.drop(columns="monthly_charges")
    if mutation == "nan": data.loc[0, "monthly_charges"] = np.nan
    if mutation == "inf": data.loc[0, "monthly_charges"] = np.inf
    if mutation == "range": data.loc[0, "monthly_charges"] = -1
    if mutation == "labels": data.loc[0, "has_churned"] = 2
    if mutation == "single-class": data["has_churned"] = 1
    if mutation == "tiny": data = data.head(10)
    if mutation == "extra": data["future_churn"] = 0
    if mutation == "fractional-binary": data["contract_monthly"] = 0.5
    if mutation == "empty-id": data.loc[0, "customer_id"] = " "
    with pytest.raises(ValueError): validate_data(data, labeled=True)


@pytest.mark.parametrize("value", ["../escape", "a/b", "", "x" * 65, "a\\b", ".", "C:drive"])
def test_invalid_ids(value):
    with pytest.raises(ValueError): identifier(value)


@pytest.mark.parametrize("key,value", [("seed", True), ("seed", -1), ("test_fraction", 0.9), ("min_roc_auc", float("nan")), ("decision_threshold", 0), ("unknown", 1)])
def test_config_validation(tmp_path, key, value):
    path = tmp_path / "config.yaml"
    path.write_text(yaml.safe_dump(DEFAULT_CONFIG | {key: value}))
    with pytest.raises(ValueError): config_from(path)


def test_generator_does_not_overwrite(experiment):
    _, _, source = experiment
    before = digest(source)
    with pytest.raises(FileExistsError): generate(source)
    assert digest(source) == before
