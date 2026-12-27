# Contributing to AntiTroll Shield

Contributions are subject to maintainer review. Focus on reliable evidence,
contextual accuracy, privacy, reproducible tests, and operator-controlled review.

- Use a separate branch and provide a narrow change with tests and a clear rationale.
- From the repository root, run `cd pilot && python3 -m unittest discover -v`.
- Use only synthetic or explicitly authorized, appropriately minimized examples.
  Never commit real chat data, databases, bot tokens, or proprietary third-party code.
- Include false-positive and false-negative regression cases when changing triage.
- Preserve shadow mode: a classifier output alone must not trigger sanctions.
- Disclose external processing, new dependencies, and material limitations.
- Follow the [security reporting instructions](SECURITY.md) for private vulnerabilities.

Passing unit tests is necessary but does not establish operational readiness or
real-world accuracy. Record runtime versions and separately identify live,
independent, and synthetic test evidence.
