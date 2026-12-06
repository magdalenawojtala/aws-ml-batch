from pathlib import Path

import pytest
import yaml

from batch_ml.aws_runner import execute
from batch_ml.core import DEFAULT_CONFIG, approve, generate


class MemoryS3:
    def __init__(self): self.objects = {}; self.writes = []; self.fail_on = None
    def put_object(self, *, Bucket, Key, Body, IfNoneMatch):
        assert IfNoneMatch == "*"
        if Key in self.objects: raise FileExistsError(Key)
        if self.fail_on and Key.endswith(self.fail_on): raise OSError("simulated upload interruption")
        self.objects[Key] = Body
        self.writes.append(Key)
    def download_file(self, bucket, key, path): Path(path).write_bytes(self.objects[key])


def test_cloud_lifecycle_and_claims(tmp_path):
    client = MemoryS3()
    source = tmp_path / "input.parquet"
    generate(source)
    client.objects["inputs/train.parquet"] = source.read_bytes()
    config = tmp_path / "config.yaml"
    config.write_text(yaml.safe_dump(DEFAULT_CONFIG))
    args = dict(bucket="lab", input_key="inputs/train.parquet", run_id="train-1", config_path=config)
    execute(client, stage="train", **args)
    assert client.writes[-1] == "runs/train-1/manifest.json"
    with pytest.raises(FileExistsError): execute(client, stage="train", **args)
    for name in ("model.json", "metrics.json", "manifest.json"):
        path = tmp_path / "runs/train-1" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(client.objects[f"runs/train-1/{name}"])
    approve(tmp_path, "train-1", "test-operator")
    client.objects["approvals/train-1.json"] = (tmp_path / "approvals/train-1.json").read_bytes()
    generate(tmp_path / "score.parquet", seed=43, unlabeled=True)
    client.objects["inputs/score.parquet"] = (tmp_path / "score.parquet").read_bytes()
    result = execute(client, stage="score", bucket="lab", input_key="inputs/score.parquet", run_id="score-1", model_run_id="train-1")
    assert result["rows"] == 1000
    assert client.writes[-1] == "scores/score-1/manifest.json"
    assert not any(key.startswith("approvals/") for key in client.writes)


def test_interrupted_upload_has_no_completion_marker(tmp_path):
    client = MemoryS3()
    generate(tmp_path / "input.parquet")
    client.objects["inputs/train.parquet"] = (tmp_path / "input.parquet").read_bytes()
    config = tmp_path / "config.yaml"
    config.write_text(yaml.safe_dump(DEFAULT_CONFIG))
    client.fail_on = "model.json"
    with pytest.raises(OSError):
        execute(client, stage="train", bucket="lab", input_key="inputs/train.parquet", run_id="interrupted", config_path=config)
    assert "runs/interrupted/manifest.json" not in client.objects
    assert "runs/interrupted/claim.json" in client.objects
