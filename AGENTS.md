# AWS Batch ML Lab

This is a personal learning lab, not a production or legally certified platform.

Read `.specify/memory/constitution.md` and `.specify/feature.json`, then the active feature's spec, plan and tasks before implementation. Follow the installed Spec Kit instructions under `.claude/skills/speckit-*/SKILL.md`; these shared workflows may be followed directly by Codex. The configured integration is still Claude; do not pretend Codex slash commands are installed. Host PowerShell script execution was blocked, so equivalent preparation was done directly and recorded in the feature research.

Current baseline: synthetic churn, Python 3.12, local JSON registry, CDK Python. Glue, Managed MLflow and AI Act controls are later milestones. Do not silently restore the old SaleScore product scope from docs/history.

Use the project venv. Run `python -m pytest -q`; CDK tests need Node.js 22 in PATH (portable `.tools/node.exe` exists on the initial workstation). Tests do not deploy. Keep generated data, venv and cdk.out out of Git. Do not commit unrelated pre-existing untracked Spec Kit extensions.

Preserve immutable run IDs, explicit approval, input validation and model integrity checks. Any new behavior needs a corresponding acceptance scenario and appropriate tests. Describe cloud runtime behavior as unverified until deployed and tested. Never assert AI Act compliance based on passing technical tests.
