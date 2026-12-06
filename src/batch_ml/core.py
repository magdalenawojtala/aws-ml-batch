"""Shared local/cloud lifecycle. Artifacts are append-only and models are plain JSON."""
from __future__ import annotations

import hashlib
import importlib.metadata
import json
import math
import platform
import re
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

FEATURES = ["tenure_months", "monthly_charges", "support_tickets", "contract_monthly"]
DEFAULT_CONFIG = {"schema_version": 1, "model_name": "churn", "seed": 42,
                  "test_fraction": 0.25, "min_roc_auc": 0.65, "decision_threshold": 0.5}


def identifier(value: str) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", value):
        raise ValueError("Invalid run identifier: use 1..64 letters, digits, underscores or hyphens")
    return value


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def write_json(path: Path, value: dict) -> None:
    # Exclusive create prevents accidental overwrite, even with concurrent writers.
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, sort_keys=True, indent=2, allow_nan=False)
        stream.write("\n")


def read_json(path: Path) -> dict:
    with path.open(encoding="utf-8") as stream:
        value = json.load(stream)
    if not isinstance(value, dict):
        raise ValueError(f"Expected a JSON object in {path.name}")
    return value


def config_from(path: Path | None = None) -> dict:
    value = DEFAULT_CONFIG.copy() if path is None else yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict) or set(value) != set(DEFAULT_CONFIG):
        raise ValueError("Configuration must contain exactly the documented fields")
    if type(value["schema_version"]) is not int or value["schema_version"] != 1 or value["model_name"] != "churn":
        raise ValueError("Only schema_version 1 and model_name churn are supported")
    if type(value["seed"]) is not int or not 0 <= value["seed"] < 2**32:
        raise ValueError("seed must be an unsigned 32-bit integer")
    for key, low, high in [("test_fraction", 0.1, 0.4), ("min_roc_auc", 0, 1), ("decision_threshold", 0, 1)]:
        v = value[key]
        if type(v) not in (int, float) or not math.isfinite(v) or not low <= v <= high:
            raise ValueError(f"Invalid {key}")
    if not 0 < value["decision_threshold"] < 1:
        raise ValueError("decision_threshold must be strictly between 0 and 1")
    return value


def validate_data(data: pd.DataFrame, labeled: bool) -> None:
    expected = {"customer_id", *FEATURES}
    if labeled:
        expected.add("has_churned")
    if set(data.columns) != expected or len(data.columns) != len(expected):
        raise ValueError(f"Expected columns: {sorted(expected)}")
    if data.empty or (labeled and len(data) < 40):
        raise ValueError("Empty scoring data or fewer than 40 training rows")
    ids = data["customer_id"]
    if ids.isna().any() or ids.duplicated().any() or not ids.map(lambda x: isinstance(x, str) and bool(x.strip())).all():
        raise ValueError("customer_id must be unique nonempty strings")
    bounds = {"tenure_months": (0, 120), "monthly_charges": (0, 500), "support_tickets": (0, 50), "contract_monthly": (0, 1)}
    for column, (low, high) in bounds.items():
        values = data[column]
        if not pd.api.types.is_numeric_dtype(values) or values.isna().any() or not np.isfinite(values.to_numpy(dtype=float)).all():
            raise ValueError(f"{column} must be finite numeric values")
        if not values.between(low, high).all():
            raise ValueError(f"{column} outside valid range")
    if not data["contract_monthly"].isin([0, 1]).all():
        raise ValueError("contract_monthly must be binary")
    if labeled:
        labels = data["has_churned"]
        if not labels.isin([0, 1]).all() or set(labels.unique()) != {0, 1} or labels.value_counts().min() < 4:
            raise ValueError("Training needs binary labels and at least 4 examples of each class")


def generate(output: Path, rows: int = 1000, seed: int = 42, unlabeled: bool = False) -> dict:
    if not 40 <= rows <= 1_000_000 or not 0 <= seed < 2**32:
        raise ValueError("rows must be 40..1000000 and seed an unsigned 32-bit integer")
    rng = np.random.default_rng(seed)
    data = pd.DataFrame({"customer_id": [f"synthetic-{seed}-{i:07d}" for i in range(rows)],
                         "tenure_months": rng.integers(0, 121, rows),
                         "monthly_charges": rng.uniform(10, 200, rows).round(2),
                         "support_tickets": rng.poisson(2, rows),
                         "contract_monthly": rng.integers(0, 2, rows)})
    logits = -2.0 - 0.035 * data.tenure_months + 0.015 * data.monthly_charges + 0.6 * data.support_tickets + 1.2 * data.contract_monthly
    if not unlabeled:
        data["has_churned"] = rng.binomial(1, 1 / (1 + np.exp(-logits)))
    validate_data(data, labeled=not unlabeled)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("xb") as stream:
        data.to_parquet(stream, index=False)
    return {"stage": "generate", "status": "completed", "rows": rows, "sha256": digest(output)}


def source_hash() -> str:
    h = hashlib.sha256()
    for path in sorted(Path(__file__).parent.glob("*.py")):
        h.update(path.name.encode())
        h.update(path.read_bytes())
    return h.hexdigest()


def train(input_path: Path, config_path: Path, root: Path, run_id: str) -> dict:
    identifier(run_id)
    config = config_from(config_path)
    input_hash = digest(input_path)
    data = pd.read_parquet(input_path)
    validate_data(data, labeled=True)
    if digest(input_path) != input_hash:
        raise ValueError("Input changed while reading")
    folder = root / "runs" / run_id
    folder.mkdir(parents=True, exist_ok=False)
    try:
        x_train, x_test, y_train, y_test = train_test_split(data[FEATURES], data.has_churned,
            test_size=config["test_fraction"], random_state=config["seed"], stratify=data.has_churned)
        estimator = make_pipeline(StandardScaler(), LogisticRegression(random_state=config["seed"], max_iter=1000))
        estimator.fit(x_train, y_train)
        probability = estimator.predict_proba(x_test)[:, 1]
        auc = float(roc_auc_score(y_test, probability))
        metrics = {"roc_auc": auc, "brier_score": float(brier_score_loss(y_test, probability)),
                   "train_rows": len(x_train), "test_rows": len(x_test), "passed": auc >= config["min_roc_auc"]}
        scaler, classifier = estimator.steps[0][1], estimator.steps[1][1]
        model = {"schema_version": 1, "features": FEATURES, "mean": scaler.mean_.tolist(),
                 "scale": scaler.scale_.tolist(), "coefficients": classifier.coef_[0].tolist(),
                 "intercept": float(classifier.intercept_[0]), "threshold": config["decision_threshold"]}
        write_json(folder / "model.json", model)
        write_json(folder / "metrics.json", metrics)
        manifest = {"schema_version": 1, "stage": "train", "status": "candidate" if metrics["passed"] else "rejected",
                    "run_id": run_id, "created_at": now(), "input_sha256": input_hash,
                    "model_sha256": digest(folder / "model.json"), "metrics_sha256": digest(folder / "metrics.json"),
                    "source_sha256": source_hash(), "config": config, "rows": len(data),
                    "python": platform.python_version(), "dependencies": {p: importlib.metadata.version(p) for p in ("numpy", "pandas", "scikit-learn", "pyarrow")}}
        write_json(folder / "manifest.json", manifest)
        if not metrics["passed"]:
            raise ValueError(f"Quality gate failed: ROC AUC {auc:.4f} < {config['min_roc_auc']}")
        return manifest
    except Exception as exc:
        write_json(folder / "failure.json", {"stage": "train", "status": "failed", "error_type": type(exc).__name__, "created_at": now()})
        raise


def candidate(root: Path, run_id: str) -> tuple[Path, dict]:
    folder = root / "runs" / identifier(run_id)
    manifest = read_json(folder / "manifest.json")
    if manifest.get("run_id") != run_id or manifest.get("stage") != "train" or manifest.get("status") != "candidate":
        raise ValueError("Model is not an eligible candidate")
    for artifact, key in [("model.json", "model_sha256"), ("metrics.json", "metrics_sha256")]:
        if digest(folder / artifact) != manifest.get(key):
            raise ValueError(f"Integrity failure: {artifact}")
    metrics = read_json(folder / "metrics.json")
    auc = metrics.get("roc_auc")
    if metrics.get("passed") is not True or not isinstance(auc, (int, float)) or not math.isfinite(auc) or auc < manifest["config"]["min_roc_auc"]:
        raise ValueError("Model did not pass the evaluation gate")
    return folder, manifest


def approve(root: Path, model_run_id: str, reviewer: str) -> dict:
    if not reviewer.strip():
        raise ValueError("Reviewer must be nonempty")
    folder, _ = candidate(root, model_run_id)
    record = {"schema_version": 1, "model_run_id": model_run_id, "manifest_sha256": digest(folder / "manifest.json"),
              "reviewer": reviewer.strip(), "approved_at": now()}
    write_json(root / "approvals" / f"{model_run_id}.json", record)
    return record


def score(input_path: Path, root: Path, model_run_id: str, run_id: str) -> dict:
    identifier(run_id)
    folder, manifest = candidate(root, model_run_id)
    approval = read_json(root / "approvals" / f"{model_run_id}.json")
    if approval.get("model_run_id") != model_run_id or approval.get("manifest_sha256") != digest(folder / "manifest.json") or not approval.get("reviewer"):
        raise ValueError("Approval does not match model manifest")
    input_hash = digest(input_path)
    data = pd.read_parquet(input_path)
    validate_data(data, labeled=False)
    if digest(input_path) != input_hash:
        raise ValueError("Input changed while reading")
    model = read_json(folder / "model.json")
    if model.get("schema_version") != 1 or model.get("features") != FEATURES:
        raise ValueError("Unsupported model schema")
    mean, scale, coef = (np.asarray(model[k], dtype=float) for k in ("mean", "scale", "coefficients"))
    if any(v.shape != (len(FEATURES),) or not np.isfinite(v).all() for v in (mean, scale, coef)) or (scale <= 0).any():
        raise ValueError("Invalid model parameters")
    if not math.isfinite(model["intercept"]) or not 0 < model["threshold"] < 1:
        raise ValueError("Invalid model intercept or threshold")
    logits = ((data[FEATURES].to_numpy(dtype=float) - mean) / scale) @ coef + model["intercept"]
    probability = 1 / (1 + np.exp(-np.clip(logits, -700, 700)))
    output = root / "scores" / run_id
    output.mkdir(parents=True, exist_ok=False)
    try:
        predictions = pd.DataFrame({"customer_id": data.customer_id, "prediction": (probability >= model["threshold"]).astype(int),
                                    "prediction_probability": probability})
        predictions.to_parquet(output / "predictions.parquet", index=False)
        result = {"schema_version": 1, "stage": "score", "status": "completed", "run_id": run_id,
                  "model_run_id": model_run_id, "model_sha256": manifest["model_sha256"], "input_sha256": input_hash,
                  "approval_sha256": digest(root / "approvals" / f"{model_run_id}.json"),
                  "output_sha256": digest(output / "predictions.parquet"), "rows": len(data), "created_at": now()}
        write_json(output / "manifest.json", result)
        return result
    except Exception as exc:
        write_json(output / "failure.json", {"stage": "score", "status": "failed", "error_type": type(exc).__name__, "created_at": now()})
        raise
