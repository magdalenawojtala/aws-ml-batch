# AWS preparation — not deployed

## Architecture
S3 input -> Step Functions Standard -> Batch Fargate container -> versioned S3 artifacts. Training and scoring have separate state machines/job roles. Training only writes `runs/*`; scoring only writes `scores/*`. Neither can write `approvals/*`. Configuration is baked into the image; change config by building a new image digest.

Public subnets with no ingress avoid a NAT gateway for the lab. Tasks use public IPs for outbound AWS access. This is a learning cost tradeoff, not production network guidance. No automatic schedule exists. Fargate and public IPv4 usage, S3, logs and Step Functions incur costs after deployment. S3 and logs are retained on stack deletion.

## Offline synthesis
Install Python dependencies and Node.js 22. Use a syntactically valid example ECR digest for offline inspection only:

```powershell
# Jeśli korzystasz z przygotowanego lokalnie przenośnego Node:
$env:PATH = "$PWD\.tools;" + $env:PATH
$env:BATCH_ML_IMAGE_URI = '123456789012.dkr.ecr.eu-central-1.amazonaws.com/batch-ml@sha256:' + ('a' * 64)
.venv\Scripts\python.exe -m infra.app
```

This writes `cdk.out/`; it does not deploy. The example image does not exist. Tests synthesize the same stack automatically and inspect permissions/resources. For real deployment, replace the example with the digest of a built and tested image in your ECR repository.

## Later deployment checklist
1. Select AWS account/region and budget; install AWS CLI/CDK CLI and review credentials.
2. Build the image with `docker build --platform linux/amd64 -t batch-ml .`; run CLI smoke tests in the container. Publish to an ECR repository you own and capture its immutable digest. ECR provisioning/publishing is not automated in this baseline.
3. Set `BATCH_ML_IMAGE_URI`. With the venv Python on PATH, bootstrap the chosen account if necessary, inspect `cdk diff`, then explicitly deploy. Do not deploy the example digest.
4. Upload generated labeled and unlabeled Parquet files under `inputs/` in the output bucket. Use fresh input keys for each dataset.
5. Start the training state machine with `{"input_key":"inputs/train.parquet","run_id":"train-001"}`. Inspect the completed model, metrics and manifest in `runs/train-001/`.
6. Download all three files into `artifacts/runs/train-001/`. Review them, run the local `approve` command, then upload the resulting `artifacts/approvals/train-001.json` to `approvals/train-001.json` using a separate operator identity. The baseline intentionally creates no approval-capable workload role. Operator access must be configured separately.
7. Start scoring with `{"input_key":"inputs/score.parquet","run_id":"score-001","model_run_id":"train-001"}`. Inspect `scores/score-001/manifest.json` and predictions.
8. Test missing approval, invalid data and interrupted execution on the real deployment before treating it as verified.

## Failure semantics and limits
A conditional `claim.json` reserves each run ID; automatic job retries are disabled. Reuse fails, including after interrupted runs. Inspect logs and retry with a NEW ID. Objects may remain after a partial upload, but the completion manifest is uploaded last. Consumers must require it and check status. No deployment, Docker build, authenticated approval service, SNS alerting or production hardening has been verified in this iteration. Input hashes identify downloaded bytes; use immutable input keys/version controls for repeatability across cloud executions.

Source: [AWS Batch integration](https://docs.aws.amazon.com/step-functions/latest/dg/connect-batch.html), [CDK Batch job definitions](https://docs.aws.amazon.com/cdk/api/v2/python/aws_cdk.aws_batch/CfnJobDefinition.html).
