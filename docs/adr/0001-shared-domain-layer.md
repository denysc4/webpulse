# ADR-0001: Shared domain layer

## Status
Accepted, 2026-12-22.

## Context
Several planned tasks need types and functions that the layer table puts in packages their users may not import
([plan review M0](../arch/plan-M0.md), V1 and V2):
- the crawler (M2.5), the scraper (M10.4) and storage (M4.3, M10.5) need `Issue` and result types planned in `checks`;
- storage needs `normalize_url`, planned in `crawler`, to compute the issue fingerprint.

## Decision
- Add `webpulse/domain/`, which imports only the standard library.
- It holds `PageSnapshot`, `Issue`, `Severity`, `MetricValue`, `CheckResult`, the `LinkCheck` result, `Item`,
  `normalize_url` and `fingerprint`.
- Every package may import `domain`.
- `checks` and `scraper` use `domain` and no longer import `crawler`.
- The `Check` protocol stays in `checks/base.py`, because it depends on `WebDriver`.
- Only data types and pure functions belong in `domain`.

## Consequences
- The import-linter contracts (M0.5) need no exceptions.
- The layer table in `CLAUDE.md` and the tree in [02-architecture.md](../../plan/02-architecture.md) change.
- Tasks that create or use these types and functions place them in `domain`.
- Rejected: letting `storage`, `crawler` and `scraper` import `checks.base`, which couples them to checks.

Task: milestone M0, [03-tasks.md](../../plan/03-tasks.md).
