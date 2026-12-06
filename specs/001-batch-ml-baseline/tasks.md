# Tasks: Batch ML baseline

## Phase 1 - Setup
- [x] T001 Preserve former design and update `.specify/memory/constitution.md` for the agreed lab scope.
- [x] T002 Create `pyproject.toml`, ignore files and `configs/churn.yaml`.

## Phase 2 - Foundation
- [x] T003 Add input/config/artifact validation and provenance in `src/batch_ml/core.py`.

## Phase 3 - US1: reproducible training
Independent test: train twice on generated data and compare metrics.
- [x] T004 [US1] Write lifecycle and invalid-data tests in `tests/test_core.py`.
- [x] T005 [US1] Implement synthetic data, preprocessing and holdout training in `src/batch_ml/core.py`.
- [x] T006 [US1] Expose generation/training in `src/batch_ml/cli.py`.

## Phase 4 - US2: approved scoring
Independent test: reject unapproved/tampered model; approved model yields probabilities without overwriting outputs.
- [x] T007 [US2] Implement immutable approvals and pinned scoring in `src/batch_ml/core.py`.
- [x] T008 [US2] Exercise CLI walkthrough and rejection behavior in `tests/test_cli.py`.

## Phase 5 - US3: cloud preparation
Independent test: synthesize offline and assert resource permissions and workflow topology.
- [x] T009 [US3] Implement S3 adapter and transport tests in `src/batch_ml/aws_runner.py` and `tests/test_aws_runner.py`.
- [x] T010 [US3] Implement AWS CDK resources and assertions in `infra/stack.py` and `tests/test_infra.py`.
- [x] T011 [US3] Add `Dockerfile` and cloud preparation instructions in `docs/aws.md`.

## Phase 6 - Verification and learning handoff
- [x] T012 Add walkthrough, governance backlog and CI in `README.md`, `docs/learning-backlog.md`, `.github/workflows/test.yml`.
- [x] T013 Run tests, local demo and synthesis; record evidence in `specs/001-batch-ml-baseline/validation.md`.

Dependencies: T001-T003 precede US1; US2 uses US1 artifacts; US3 reuses US1/US2 core; T013 follows all implementation. Documentation and infrastructure design can be worked on independently after contracts; execution is sequential in this session. MVP is US1, then US2, then US3.
