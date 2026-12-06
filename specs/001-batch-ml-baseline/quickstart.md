# Quickstart and acceptance walkthrough

Follow the commands in [README](../../README.md). Run generation -> training -> inspect metrics -> approve -> score. Verify `artifacts/scores/score-001/manifest.json` points to `train-001`, identifies the input hash and reports 1000 rows.

Negative exercises: score before approval; set min_roc_auc to 1; alter model.json after approval; rerun an existing ID; inject duplicate customer IDs. Each must fail rather than publish a successful result. Automated acceptance coverage is in `tests/`.

Cloud workflow: see [AWS guide](../../docs/aws.md). No deployment is required for baseline acceptance.
