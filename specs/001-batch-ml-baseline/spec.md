# Feature Specification: Batch ML learning baseline

**Feature Branch**: `001-batch-ml-baseline`
**Created**: 2026-12-06
**Status**: Implemented and locally validated; cloud execution not yet verified
**Input**: Personal learning lab. First build a working baseline, then incrementally implement lessons from AI Act. User selected synthetic churn locally plus AWS infrastructure for later deployment.

## User Scenarios & Testing

### User Story 1 - Reproduce a training experiment (Priority: P1)
As the learner I generate synthetic customers, train a churn model and inspect held-out evaluation and provenance without a cloud account.
**Independent Test**: Generate 1000 customers, train twice with the same configuration, compare held-out metrics and input fingerprints.
**Acceptance Scenarios**:
1. Given valid synthetic data, training produces a candidate, metrics, model and a manifest identifying inputs and configuration.
2. Given the same inputs and seed in the same software environment, metrics and predictions are reproducible.
3. Given invalid data or a failed quality threshold, the model cannot be approved.

### User Story 2 - Approve and score a pinned model (Priority: P1)
As the learner I explicitly approve a candidate and score a separate unlabeled batch, keeping earlier outputs.
**Independent Test**: Scoring an unapproved candidate fails; after approval it returns one probability per customer. A second execution never overwrites the first.
**Acceptance Scenarios**:
1. Given an unapproved or altered model artifact, scoring fails before publishing predictions.
2. Given an approved model and valid scoring inputs, output links to the exact model and input fingerprint.
3. Given an existing run identifier, execution fails without changing its artifacts.

### User Story 3 - Prepare the cloud equivalent (Priority: P2)
As the learner I inspect infrastructure definitions and validate them offline before incurring cloud charges.
**Independent Test**: Generate and inspect infrastructure templates with no account credentials; check storage security, separate training/scoring permissions and workflow failure paths.
**Acceptance Scenarios**:
1. Templates define container execution, orchestration, storage and logs, with separate training and scoring entry points.
2. Workload identities cannot write approval records.
3. Cloud jobs use the same validated training and scoring code; deployment is explicit and not performed by tests.

### Edge Cases
Empty/duplicate IDs, non-finite/out-of-range features, missing or non-binary labels, one-class data, tiny datasets, invalid configuration, path traversal in identifiers, absent approval, failed evaluation, modified model, concurrent duplicate run identifiers, interrupted cloud upload.

## Requirements
### Functional Requirements
- **FR-001**: Generate labeled and unlabeled synthetic churn data with a fixed seed.
- **FR-002**: Validate data and configuration before training or scoring; never use IDs or labels as model inputs.
- **FR-003**: Separate training and evaluation and fit preprocessing only on the training partition.
- **FR-004**: Record evaluation, configuration, input/model fingerprints and software/source provenance per training run.
- **FR-005**: Require a passing evaluation and an explicit approval record before scoring.
- **FR-006**: Pin the approved model version and validate artifact integrity before loading it.
- **FR-007**: Publish probabilities with customer IDs and preserve previous executions; failed runs are not successful runs.
- **FR-008**: Prepare offline-testable infrastructure and cloud adapters, without deploying.
- **FR-009**: Document known governance gaps; never label this baseline AI Act compliant.
- **FR-010**: Include automated positive and negative tests of these acceptance scenarios.

### Key Entities
Dataset (customer records, fingerprint); Candidate (model, evaluation, provenance); Approval (candidate fingerprint, reviewer, timestamp); Scoring run (pinned model, input fingerprint, predictions); Learning backlog (requirement, control, evidence, status).

## Success Criteria
- **SC-001**: One documented walkthrough generates data, trains, approves and scores 1000 customers locally.
- **SC-002**: Every successful run has a manifest and independently readable output.
- **SC-003**: All defined rejection scenarios preserve existing results and produce a nonzero failure.
- **SC-004**: Infrastructure validation requires no cloud credentials or paid resources.

## Assumptions
Single learner; synthetic tabular binary churn; no real decisions about people. Local reviewer identity is self-declared, not authentication. Synthetic quality metrics are not evidence of real-world usefulness. Cloud deployment and live verification are a later milestone. Managed MLflow, distributed Glue features, schedules, real data and legal compliance assessment are explicitly deferred.

## Clarifications
- 2026-12-06: User chose local churn plus prepared AWS infrastructure.
- Scope narrowed from the old multi-client SaleScore platform to an educational baseline.
