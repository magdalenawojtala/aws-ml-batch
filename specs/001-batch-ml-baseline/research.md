# Research and decisions

- Retain AWS Batch + Step Functions: AWS supports `batch:submitJob.sync` for Standard workflows: https://docs.aws.amazon.com/step-functions/latest/dg/connect-batch.html
- CDK is the infrastructure source of truth; synthesize without account lookups. Container image is an explicit ECR digest supplied at deployment, not `latest`.
- Local registry is an intentional baseline simplification. Future MLflow work must use version/alias APIs rather than deprecated stages: https://mlflow.org/docs/latest/ml/model-registry/workflow
- Train a standardized logistic regression and serialize only feature order, scaler statistics, coefficients and intercept to JSON. Scoring uses NumPy; there is no pickle deserialization.
- Pin the numerical/ML stack to stable wheel versions; the latest pandas wheel was blocked by Windows application control. No security settings changed. Freeze the full environment after validation. Linux Docker uses the pinned direct ML dependencies and must be built/tested before AWS deployment.
- Synthetic data has a known probabilistic generating process; random stratified holdout is suitable for this exercise. Real customer snapshots need a temporal split and leakage review.
- A self-declared local reviewer is educational workflow evidence only. AWS workloads have no approval-write permission. Production requires authenticated approvals, independent validation and governance review.
- Spec Kit PowerShell execution was blocked by the host execution policy; use its installed command instructions, templates and feature pointer directly. Do not change host security settings. Git branch creation is performed directly as the equivalent of the blocked hook.
