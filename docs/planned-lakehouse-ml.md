# Planned lab: Iceberg, Ossie, Docker and Evidently

Decision recorded: 2026-12-07. These are agreed future design assumptions, not implemented capabilities or deployment approval. Preserve the local synthetic baseline. Create feature specs and acceptance tests before implementation.

## Target environment and flow

Develop from VS Code on Windows with Docker Desktop/WSL2 and Linux containers. Start with a small AWS development environment in one region:

Synthetic transaction history -> Iceberg v2 on S3 / Glue Data Catalog -> Athena feature engineering -> Iceberg feature table -> immutable Parquet training export -> aws-ml-batch training/evaluation -> explicit approval -> batch scoring -> monitoring.

Use a dedicated Athena workgroup, scan limits and budget alerts (alerts are not spending caps). Define resources with CDK and inspect the deployment diff. The baseline uses public-subnet Fargate egress without NAT; reassess networking costs and security before deployment. No deployment is part of this documentation change.

Glue Data Catalog does not require a Glue Spark job. Defer distributed Glue/PySpark until needed. Docker runs the client/adapter locally but Athena computation still runs in AWS. A fully offline Iceberg environment would require a separate local engine/catalog and adapter compatibility tests; it is not delivered by this first setup.

## Docker and portability requirements

- Maintain a `batch-ml` image for training, evaluation and scoring and introduce a separate `feature-builder` image for Ossie validation, supported SQL generation and job submission.
- Build once and promote the same immutable image digest through dev/test/prod. Publish images to ECR; do not rely on mutable tags for reproducibility.
- Pin base images and dependencies; select and test the same Linux CPU architecture locally and in Batch. Capture image digest, source revision and effective configuration in manifests.
- Keep trained model artifacts and fitted preprocessing parameters immutable and separate from the image. Select artifacts explicitly and verify hashes before use. Preserve existing approval checks.
- Inject environment-specific storage/catalog settings at runtime. Do not bake credentials into images; use workload IAM roles in AWS.
- Provide Docker Compose/local commands for lifecycle experiments. Cloud-dependent commands must be clearly identified.
- Acceptance: the same scoring image digest and model artifact run locally and in Batch, with predictions matching within an explicitly documented tolerance. Demonstrate rollback to an older image/model/definition combination.
- Current state: a baseline Dockerfile exists; build/run portability, ECR promotion and live Batch execution remain to be verified.

## Iceberg and historical features

Start with synthetic `transactions`, `observations` (customer plus observation time) and `customer_features` tables. Include event time and information-availability time in the source history. Candidate features include purchase count, spend and average order value over a 90-day window.

Pin a snapshot for every input table. Distinguish event time, information availability, observation time and execution time. A snapshot alone does not prevent temporal leakage. Preserve snapshots and underlying files for the experiment's retention period; a recorded snapshot ID is insufficient after deletion.

Record snapshot IDs, observation parameters, generated SQL, execution ID, adapter version, definition copy/hash and exported dataset location/hash. Retain the immutable Parquet export as the ML input boundary.

Acceptance: build features with definition A, change to B (e.g. exclude cancelled orders), then reproduce A using its recorded inputs and execution context. Also test that future/late information is excluded when reconstructing what was available at prediction time. Compare feature values rather than requiring identical Parquet bytes after regeneration.

## Ossie: executable definitions within a supported scope

Use Ossie for shared dataset/field/relationship descriptions and supported business aggregations. The planned Python adapter validates a pinned Ossie document and translates a documented subset into Athena SQL. Reject unsupported constructs; do not assume arbitrary Ossie SQL can execute unchanged in Athena or Spark.

The adapter is not implemented. Historical observation windows, point-in-time joins and snapshot selection remain explicit pipeline responsibilities unless a tested standard mapping is established. Fitted scaling, imputation and model objective functions are not automatically Ossie metrics.

Preserve the exact definition document and hash per run, not merely the specification version. Do not invent standard Ossie version-history fields. Model-level snapshots plus run references are the initial approach; per-metric history remains an exploratory requirement.

## Evidently: batch evaluation and monitoring

Add a separate monitoring job/container using the Evidently Python library, with versions and configuration pinned. Initially persist reports and machine-readable results as artifacts in S3; a hosted dashboard is optional future work.

- Before scoring: evaluate feature data quality and compare the current batch with an explicitly chosen reference dataset.
- After scoring: inspect prediction distributions and drift.
- When ground truth arrives: join labels to the correct prediction IDs and observation horizons, then evaluate classification performance and relevant segments.
- Record reference/current dataset identifiers, model and feature-definition hashes, monitoring configuration, thresholds and library/image versions.
- Compare compatible feature definitions. A deliberate definition change can cause distribution changes; flag it separately and require an explicit reference/baseline decision instead of interpreting it as unexplained population drift.
- Drift alone does not prove performance degradation. Define which quality failures block execution and which signals request investigation; do not auto-approve or auto-retrain solely on drift.

Ossie describes meaning and supported calculations; Evidently evaluates observed data and model outputs. No native Ossie-to-Evidently integration is assumed: our pipeline supplies datasets and provenance. Neither tool establishes AI Act compliance. Any legal evidence mapping remains a separate learning milestone.

## Incremental delivery

1. Verify the existing model container locally and specify immutable promotion and provenance.
2. Add synthetic transaction history, Iceberg tables and a point-in-time feature experiment in Athena.
3. Implement a narrow Ossie adapter and prove that the executed feature logic comes from the pinned definition.
4. Connect an immutable Parquet export to training/scoring and demonstrate historical replay and local/Batch parity.
5. Add Evidently batch reports, delayed-label evaluation and explicit response rules.

## References

- Ossie: https://github.com/apache/ossie
- Athena / Iceberg: https://docs.aws.amazon.com/athena/latest/ug/querying-iceberg.html
- Snapshot queries: https://docs.aws.amazon.com/athena/latest/ug/querying-iceberg-time-travel-and-version-travel-queries.html
- Glue / Iceberg: https://docs.aws.amazon.com/glue/latest/dg/aws-glue-programming-etl-format-iceberg.html
- Evidently: https://www.evidentlyai.com/ml-monitoring
