# CLI and cloud contract

`python -m batch_ml generate --output PATH --rows 1000 --seed 42 [--unlabeled]`
`python -m batch_ml train --input PATH --config configs/churn.yaml --root artifacts --run-id train-001`
`python -m batch_ml approve --root artifacts --model-run-id train-001 --reviewer NAME`
`python -m batch_ml score --input PATH --root artifacts --model-run-id train-001 --run-id score-001`

Success emits a JSON event; errors emit JSON on stderr and exit 1. No command trains during scoring or approves during training. Existing runs fail without overwrite. `--root` defaults to artifacts. Inputs and config are read-only.

AWS container: `python -m batch_ml.aws_runner train|score --bucket BUCKET --input-key KEY --run-id ID [--model-run-id ID]`. Training config is baked into the immutable image. Caller uploads Parquet input beforehand. Model approval is a separate operator action documented in quickstart. Cloud run manifests are completion markers; partial prefixes must not be consumed.

Step Functions training input: `{"input_key":"inputs/train.parquet","run_id":"train-001"}`. Scoring additionally requires `"model_run_id":"train-001"`. JSONPath fields are passed as Batch command arguments, never shell commands.
