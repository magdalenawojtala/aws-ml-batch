# Platform scope: Batch ML learning lab

Updated: 2026-12-06. Supersedes the SaleScore product draft, preserved at `docs/history/salescore-spec-v2.md`.

The user wants a personal lab: establish a baseline first, then adapt it as they study AI Act. First feature: [001-batch-ml-baseline](../../specs/001-batch-ml-baseline/spec.md).

Baseline: synthetic churn, local reproducible training, quality gate, explicit approval, batch scoring, versioned artifacts, tests, and CDK infrastructure for later AWS deployment. No real data, multi-client product, automatic recurring costs or assertion of legal compliance.

Next milestones: AWS deployment verification; Glue feature processing; Managed MLflow integration; temporal datasets and monitoring; progressively applicable AI Act controls. Prioritize each milestone with the learner rather than treating the old product portfolio as committed scope.
