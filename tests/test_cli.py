import json
import os
import subprocess
import sys
from pathlib import Path


def test_cli_walkthrough(tmp_path):
    project = Path(__file__).resolve().parents[1]
    env = os.environ | {"PYTHONPATH": str(project / "src")}
    def run(*args, expected=0):
        result = subprocess.run([sys.executable, "-m", "batch_ml", *map(str, args)], cwd=project, env=env, capture_output=True, text=True)
        assert result.returncode == expected, result.stderr
        return json.loads(result.stdout if expected == 0 else result.stderr)
    training = tmp_path / "train.parquet"
    scoring = tmp_path / "score.parquet"
    run("generate", "--output", training)
    run("generate", "--output", scoring, "--seed", 43, "--unlabeled")
    run("train", "--input", training, "--root", tmp_path, "--run-id", "train-001")
    run("score", "--input", scoring, "--root", tmp_path, "--run-id", "score-001", "--model-run-id", "train-001", expected=1)
    run("approve", "--root", tmp_path, "--model-run-id", "train-001", "--reviewer", "test")
    result = run("score", "--input", scoring, "--root", tmp_path, "--run-id", "score-001", "--model-run-id", "train-001")
    assert result["rows"] == 1000 and result["status"] == "completed"
