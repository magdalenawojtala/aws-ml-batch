# Batch ML Lab Constitution

Version: 3.0.0 | Amended: 2026-12-06

## Purpose
A personal learning lab for complete batch ML workflows on AWS. Establish a working synthetic churn baseline, then incrementally translate AI Act learning into controls and evidence. The user explicitly replaced the former client-product scope; historical documents live in `docs/history/`.

## Principles
1. **Small complete increments.** Use Spec Kit specification -> plan -> tasks -> implementation -> validation. Document acceptance tests before implementation. Each increment should run independently where feasible.
2. **Local-first baseline.** The first feature must run without AWS credentials or cloud costs. One binary churn model, synthetic data, Python features and a local registry are accepted baseline choices. Glue and Managed MLflow are later features, not simulated capabilities.
3. **Separate lifecycle stages.** Training creates a candidate; explicit approval permits scoring. Scoring never silently retrains, falls back to another model or self-approves.
4. **Reproducibility and traceability.** Record effective configuration, input/model hashes, source fingerprint, dependency versions and held-out evaluation. Pin model versions. Preserve earlier executions; duplicate run IDs fail.
5. **AWS as code.** CDK Python defines infrastructure. Offline synthesis and assertions precede deployment; inspect diff before deploy. No cloud deployment without an explicit request.
6. **Fail closed.** Invalid inputs, failed gates, absent approvals and integrity failures block publication. Completion manifests are published last.
7. **Learning, not certification.** No claim of AI Act compliance. Each future governance feature identifies source requirement, applicability, control, owner, test and evidence. Synthetic metrics and self-declared local approvals are not production assurances.
8. **Scope discipline.** Do not use real personal data or make decisions about people in baseline. Changes to intended use require a new scope review.

## Evolution
Keep the learning backlog explicit. Feature plans record any exceptions. Update affected specs/tests with implementation changes. Use reviewed PRs before merging constitutional changes; current changes remain reviewable on a feature branch.
