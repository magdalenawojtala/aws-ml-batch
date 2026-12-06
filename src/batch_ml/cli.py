import argparse
import json
import sys
from pathlib import Path

from .core import approve, generate, score, train


def main():
    parser = argparse.ArgumentParser(description="Synthetic batch ML learning lab")
    commands = parser.add_subparsers(dest="command", required=True)
    gen = commands.add_parser("generate")
    gen.add_argument("--output", type=Path, required=True)
    gen.add_argument("--rows", type=int, default=1000)
    gen.add_argument("--seed", type=int, default=42)
    gen.add_argument("--unlabeled", action="store_true")
    for name in ("train", "approve", "score"):
        cmd = commands.add_parser(name)
        cmd.add_argument("--root", type=Path, default=Path("artifacts"))
        if name != "approve":
            cmd.add_argument("--input", type=Path, required=True)
            cmd.add_argument("--run-id", required=True)
        if name == "train":
            cmd.add_argument("--config", type=Path, default=Path("configs/churn.yaml"))
        else:
            cmd.add_argument("--model-run-id", required=True)
        if name == "approve":
            cmd.add_argument("--reviewer", required=True)
    args = vars(parser.parse_args())
    command = args.pop("command")
    if "input" in args:
        args["input_path"] = args.pop("input")
    if "config" in args:
        args["config_path"] = args.pop("config")
    try:
        result = {"generate": generate, "train": train, "approve": approve, "score": score}[command](**args)
        print(json.dumps(result, sort_keys=True, allow_nan=False))
    except Exception as exc:
        print(json.dumps({"stage": command, "status": "failed", "error": str(exc)}), file=sys.stderr)
        raise SystemExit(1) from exc
