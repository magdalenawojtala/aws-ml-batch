# Baseline validation

Date: 2026-12-06. Branch: `001-batch-ml-baseline`.

## Executed
- Python 3.12.10 on Windows; portable Node 22.23.5 for CDK.
- `python -m pytest -q`: **36 passed in 18.24 seconds**.
- 33 behavior tests cover training/scoring, CLI, validation, hashes, duplicate runs, explicit approval and in-memory S3 transport. Three infrastructure tests synthesize CDK, inspect resource properties and permissions, and reject mutable image tags.
- Full persistent local demonstration: 1000 labeled training examples; 750 train / 250 holdout; ROC AUC **0.9068251273**, Brier score **0.1233743106**; quality gate >=0.65 passed.
- Demo candidate `demo-train-001` explicitly approved under `codex-demo` after reviewing metrics. Separate unlabeled dataset generated with seed 43; `demo-score-001` produced **1000 predictions**.
- Dependency snapshot: `requirements-lock.txt`. Numerical/ML libraries pinned in pyproject.

## Traceability
| Requirement | Evidence |
|---|---|
| FR-001, FR-002 | Generation, schema/config rejection tests in test_core.py |
| FR-003, FR-004 | Stratified holdout, training-only scaler, metrics/hash reproducibility test, manifests |
| FR-005, FR-006 | Missing approval, rejected candidate and artifact/manifest tampering tests |
| FR-007 | Duplicate run protection, prediction cardinality and deterministic output checks |
| FR-008 | In-memory S3 lifecycle/interruption tests and CDK synthesis/assertions |
| FR-009 | README exclusions and docs/learning-backlog.md |
| FR-010 | Passing 36-test suite |

## Boundaries
No AWS deployment, real AWS execution, Docker build or remote GitHub Actions run was performed. Infrastructure is prepared and synthesized, not cloud-runtime verified. Local approvals are self-declared; the lab is not an authenticated approval system. MLflow, Glue, schedules, SNS and AI Act conformity assessment remain future milestones. Synthetic holdout scores do not establish real-world model quality.

## Environment notes
Windows application control blocked pandas 3.1.2 native imports. Using pinned pandas 2.2.3 / NumPy 2.2.6 / sklearn 1.6.1 / SciPy 1.15.3 / Arrow 19.0.1 passed all checks without changing security settings. Portable Node was downloaded from nodejs.org and checked against its published SHA-256 manifest.

Spec Kit workflow was followed through the installed instructions and artifacts. PowerShell script execution was blocked by host policy; direct equivalent setup was used, documented in research.md. The project still records the Claude integration; AGENTS.md explains how Codex uses the shared workflow. No claim is made that native Codex Spec Kit commands were installed.
