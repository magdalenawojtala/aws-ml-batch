# Data model

Customers: unique nonempty `customer_id`, `tenure_months` 0..120, `monthly_charges` 0..500, `support_tickets` 0..50, `contract_monthly` 0/1; training additionally has `has_churned` 0/1. No additional columns are accepted. At least 40 training rows and 4 examples of each class.

Config: schema_version=1, model_name=churn, integer seed, holdout fraction 0.1..0.4, minimum AUC 0..1, decision threshold strictly between 0 and 1.

Training run `runs/<run_id>/`: `model.json`, `metrics.json`, `manifest.json`. Manifest records SHA-256 of model, metrics, source code and input, effective config, package versions, row counts, status and timestamp. Manifest written last on success.

Approval `approvals/<model_run_id>.json`: model manifest SHA-256, reviewer, UTC time. Immutable create, not a mutable Production alias.

Scoring run `scores/<run_id>/`: `predictions.parquet`, `manifest.json`. Predictions contain customer_id, prediction, prediction_probability. Manifest identifies exact training run, hashes of input/model/output and row count.

IDs: 1..64 ASCII alphanumerics, underscores or hyphens, first character alphanumeric. Paths never derive from unchecked caller strings.
