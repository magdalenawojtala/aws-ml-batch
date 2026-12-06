"""S3 transport for the shared core; manifest-last publication, conditional run claims."""
import argparse
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import boto3

from .core import identifier, now, score, train


def execute(client, *, stage, bucket, input_key, run_id, model_run_id=None, config_path=Path("configs/churn.yaml")):
    if stage not in ("train", "score"):
        raise ValueError("Unsupported stage")
    identifier(run_id)
    if stage == "score": identifier(model_run_id)
    if not input_key.startswith("inputs/") or input_key.endswith("/"):
        raise ValueError("Input object must be under inputs/")
    prefix = f"{'runs' if stage == 'train' else 'scores'}/{run_id}"
    # Never overwrite an earlier/parallel attempt; retries need a new run ID.
    client.put_object(Bucket=bucket, Key=f"{prefix}/claim.json", Body=json.dumps({"created_at": now()}).encode(), IfNoneMatch="*")
    with TemporaryDirectory() as temporary:
        root = Path(temporary)
        source = root / "input.parquet"
        client.download_file(bucket, input_key, str(source))
        if stage == "score":
            for name in ("model.json", "metrics.json", "manifest.json"):
                path = root / "runs" / model_run_id / name
                path.parent.mkdir(parents=True, exist_ok=True)
                client.download_file(bucket, f"runs/{model_run_id}/{name}", str(path))
            approval = root / "approvals" / f"{model_run_id}.json"
            approval.parent.mkdir(parents=True, exist_ok=True)
            client.download_file(bucket, f"approvals/{model_run_id}.json", str(approval))
            result = score(source, root, model_run_id, run_id)
        else:
            result = train(source, config_path, root, run_id)
        folder = root / prefix
        # A manifest is a completion marker. Partial uploads have no completed manifest.
        paths = sorted(p for p in folder.iterdir() if p.name != "manifest.json") + [folder / "manifest.json"]
        for path in paths:
            with path.open("rb") as stream:
                client.put_object(Bucket=bucket, Key=f"{prefix}/{path.name}", Body=stream.read(), IfNoneMatch="*")
        return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=["train", "score"])
    parser.add_argument("--bucket", required=True)
    parser.add_argument("--input-key", required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--model-run-id")
    args = vars(parser.parse_args())
    try:
        print(json.dumps(execute(boto3.client("s3"), **args), sort_keys=True))
    except Exception as exc:
        print(json.dumps({"stage": args["stage"], "status": "failed", "error": str(exc)}), file=sys.stderr)
        raise SystemExit(1) from exc


if __name__ == "__main__": main()
