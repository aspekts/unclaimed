# Contributing

Keep this stage documentation-only. Use short branches such as docs/ranking or feat/assessment after build approval; open a review against the main development branch and merge only after an independent teammate checks the contract, sources and affected acceptance criteria. Confirm the repository's default branch before assuming its name.

Use conventional commits: docs:, feat:, fix:, test:, chore:. Prefer small coherent commits. Change API design before consumers, and record consequential trade-offs in a numbered ADR. Do not rewrite shared history.

Use British English, relative links, short tables and explicit units. Label untested source claims **Unverified — check before build**. Rules need jurisdiction, effective dates, official source, reviewer, retrieval timestamp and licence status. Never commit letters, payslips, postcodes linked to households, secrets or real-user fixtures.

Before review: inspect git diff --check, resolve local Markdown links, parse OpenAPI and check examples against schemas using available tooling. During build add pinned lint/format tooling, core unit tests and an offline integration test. No packages are required for this documentation stage; do not claim future checks have passed.
