# Implementation Plan: Batch ML learning baseline

**Branch**: `001-batch-ml-baseline` | **Date**: 2026-12-06 | **Spec**: [spec.md](spec.md)

## Summary
Implement one shared Python training/scoring core with a local CLI and an S3 adapter. Prepare AWS CDK templates for Fargate Batch and Step Functions. Explicit manual approval separates training from scoring. No deployment this iteration.

## Technical Context
- Python 3.12; pandas/Parquet, scikit-learn logistic regression with StandardScaler, YAML config, boto3.
- Local artifact directories and an explicit JSON candidate/approval registry; S3 equivalents in AWS.
- CDK Python; public subnets with no ingress and public IP for Fargate egress (lab cost tradeoff, no NAT). Private networking is deferred.
- pytest: model lifecycle, reproducibility, rejection paths, S3 adapter with in-memory fake, CDK assertions.
- 1000 synthetic rows by default. Fixed seed and stratified holdout. No real-time serving.

## Constitution Check
User has changed scope to a learning lab. Preserve the previous constitution in `docs/history/`; update current principles for incremental work. Explicitly defer mandatory Glue and managed MLflow until their learning milestones. Preserve separable training/scoring, CDK, traceability, approval and no compliance claim. Optional auto-commit hooks are disabled in git extension configuration. No commits of pre-existing untracked files.

## Project Structure
`src/batch_ml/`: core, CLI, AWS adapter. `configs/churn.yaml`: validated configuration. `infra/`: CDK app and stack. `tests/`: behavior and template tests. `specs/001-batch-ml-baseline/`: specification, plan, research, contracts, tasks, validation. `docs/`: learning backlog and previous design.

## Execution
1. Establish spec and acceptance tests.
2. Implement core and local CLI, then exercise the complete lifecycle.
3. Implement S3 transport and CDK using the same core; test failure semantics and permissions offline.
4. Record dependency versions and validation results; update checked tasks.

## Complexity Tracking
No model plugin framework yet: one model proves the lifecycle. Local JSON registry replaces a paid managed service for the first iteration. Model serialization is JSON coefficients rather than executable pickle. S3 completion manifests are uploaded last. Duplicate cloud executions use conditional claim objects and fail closed; an interrupted run uses a new ID.
