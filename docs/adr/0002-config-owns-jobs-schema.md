# ADR-0002: `config` owns the whole `jobs.yaml` schema

## Status
Accepted, 2026-12-22.

## Context
`jobs.yaml` has one root (`defaults` / `datasets` / `jobs`), but the dataset models were planned in
`scraper/schema.py`, which `config` may not import. The crawler (M10.6) and the dashboard (M12.5) need dataset
settings and may not import `scraper`. The settings priority was also defined in two different ways
([plan review M0](../arch/plan-M0.md), V3, C3, C4).

## Decision
- `config` becomes a package: `browser.py`, `crawl.py`, `datasets.py`, `jobs.py`, `loader.py`.
- `Dataset`, `Field`, `ScrollConfig` and `Job` live there; `scraper/schema.py` is dropped.
- `config` may import `domain` (for `Severity`, see [ADR-0001](0001-shared-domain-layer.md)).
- Settings priority: CLI > env > job > YAML `defaults` > built-in. The merge is applied to raw mappings before
  validation.
- Checks that need the preset registry stay in `pipeline`.

## Consequences
- The crawler and the dashboard can read dataset settings within the layer rules.
- M10.1 and M11.1 change files in `config/`.
- The `config` row and the configuration rule in `CLAUDE.md` change.
- The rate limit key is `rate_limit_s`.

Task: milestone M0 (M0.3), [03-tasks.md](../../plan/03-tasks.md).
