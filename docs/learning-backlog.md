# Learning backlog

Baseline status: educational, synthetic-only, **not assessed for AI Act compliance**.

| Milestone | Learning question | Deliverable / evidence | Status |
|---|---|---|---|
| Local baseline | Can I reproduce and trace a training/scoring run? | Manifests, hashes, held-out metrics, rejection tests | Implemented; see validation report |
| AWS execution | Does the same lifecycle work on Fargate/S3? | Real deployment diff, execution histories, cost measurement, teardown guide | Prepared, not deployed |
| Glue | When do feature transformations need distributed processing? | Glue job, input contracts, temporal leakage tests | Deferred |
| Managed MLflow | How do experiments and registry integrate across environments? | Version/alias adapter and lineage tests | Deferred |
| Intended use | What does this system do, who uses it, who is affected? | System card, roles and documented applicability/classification | Not assessed |
| Data governance | Which provenance, quality and representativeness checks apply? | Dataset documentation and validated controls | Partial technical foundation only |
| Human oversight | Who can approve, stop, override and investigate? | Authenticated workflow and responsibilities | Local demonstration only |
| Evaluation | Which subgroup, robustness and accuracy tests fit this use? | Evaluation protocol, justified thresholds, reports | Synthetic aggregate metrics only |
| Monitoring | What happens when inputs or outcomes change? | Drift and delayed-label monitoring, response tests | Not implemented |
| Compliance evidence | Which obligations apply and how do we demonstrate them? | Requirement -> applicability -> control -> owner -> test -> evidence matrix | Not assessed |

For each new lesson, create a feature spec with the intended behavior, measurable acceptance criteria and an explicit before/after comparison. Add legal references with version/date when studying the obligation. Do not equate passing a technical test with legal conformity.

## Agreed next-stage assumptions (2026-12-07)

See [Iceberg, Ossie, Docker and Evidently](planned-lakehouse-ml.md) for scope, boundaries and acceptance scenarios.

| Milestone | Deliverable | Status |
|---|---|---|
| Docker portability | Same immutable image digest locally and in Batch; model artifacts pinned separately; parity and rollback checks | Baseline Dockerfile exists; portability verification planned |
| Historical feature engineering | Iceberg/S3/Glue Catalog + Athena, point-in-time inputs and immutable Parquet exports | Planned; not deployed |
| Ossie execution | Validated definition subset translated by an adapter; definition copies/hashes in run manifests | Planned; adapter not implemented |
| Evidently monitoring | Versioned batch reports, compatible reference data, delayed-label evaluation and response rules | Planned; not implemented |
