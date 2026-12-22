# 03. Tasks

Task format:
- **ID** — `M<milestone>.<number>`
- **Estimate** — approximate hours
- **Depends on** — what must be finished earlier
- **Done when** — acceptance criteria (Definition of Done)
- All tasks are done sequentially, with no MVP split; the order is in the "Execution order" section.

General DoD rule for every task: the code passes `ruff` and `mypy`, new logic is covered by tests, CI is green.

---

## M0. Project skeleton and quality tools (~5.5 h)

### M0.1 Repository initialisation — 1 h
**Status:** ✅ done 2026-12-22, branch task/M0.1
- `uv init --package --python 3.12 --name webpulse .` (in the repository root, src layout). The existing `README.md`
  is kept. `uv` copies the git name and email into `authors`: the user decides whether to publish them.
- `.gitignore`, `.dockerignore`, `LICENSE` (MIT). `LICENSE` and `.python-version` belong to this task (the main session
  adds them to the implementer's allowlist).
- Create the package tree according to `02-architecture.md` (empty modules with a docstring), including
  `webpulse/domain/` ([ADR-0001](../docs/adr/0001-shared-domain-layer.md)) and the `webpulse/config/` package
  ([ADR-0002](../docs/adr/0002-config-owns-jobs-schema.md)).
- Dev dependencies: `ruff`, `mypy`, `pytest`, `pytest-cov`. Register the `req` and `integration` markers in
  `pyproject.toml`.
- Exclude `.claude/` from `ruff` and set `line-length` explicitly, so that this task's checks can pass.
- **Done when:** `uv run python -c "import webpulse"` works, the first commit is made.

### M0.2 Linters, types, pre-commit — 1 h
**Status:** ✅ done 2026-12-22, branch task/M0.2
- Dev dependency `pre-commit` (`ruff`, `mypy`, `pytest`, `pytest-cov` are added in M0.1; this task configures them).
- Configure `ruff` (rules `E,F,I,B,UP,SIM,PT,TID`), `mypy --strict` for `src/`.
- Ban `time.sleep` in `src/` through `flake8-tidy-imports.banned-api` (`TID251`).
- Lint scope: `.claude/` is excluded and `line-length` is set explicitly.
- `.pre-commit-config.yaml` with ruff (lint + format) and mypy. mypy is a local hook running `uv run mypy src`
  (an isolated hook environment would not see pydantic).
- **Done when:** `pre-commit run --all-files` passes.

### M0.3 Configuration — 1.5 h
- Package `config/` ([ADR-0002](../docs/adr/0002-config-owns-jobs-schema.md)): pydantic models `CrawlConfig` (start_url, urls, max_pages, max_depth, include/exclude, viewports, rate_limit_s, respect_robots), `BrowserConfig` (headless, remote_url, page_load_timeout), `AuthConfig`, `StorageConfig`, a `defaults` section; `loader.py`.
- Loading from YAML + override through env (`WEBPULSE_*`) + CLI arguments (priority: CLI > env > job > YAML `defaults` > built-in, merged as raw mappings before validation).
- The file structure is designed for jobs from the start (`defaults` / `datasets` / `jobs`, see `02-architecture.md`, decision 8). All models use `extra="forbid"`; `datasets` and `jobs` stay raw mappings on the root until M10.1 and M11.1 add their models.
- Secrets: `SecretStr` or masked URLs for values that can carry credentials (database URL, Grid URL, login values); `redacted_dump()` is the only way to serialise config.
- `jobs.example.yaml` with comments.
- **Done when:** unit tests for merging sources and for validation (invalid URL → a clear error, unknown key → an error); `jobs.example.yaml` loads; a test shows that `redacted_dump()` output contains none of the secrets set through env, YAML or CLI.

### M0.4 CI skeleton — 0.5 h
- `.github/workflows/ci.yml`: checkout → setup uv → `uv sync` → ruff → mypy → lint-imports → pytest.
- CI is verified on a real GitHub remote. The user provides the repository and must approve the one push when this
  task is reached; no agent pushes without that approval.
- **Done when:** CI is green on an empty test on the GitHub remote.

### M0.5 Infrastructure for the agent workflow — 1.5 h
**Depends on:** M0.2
- `tests/conftest.py`: the option `pytest --req M2.4` (selects a task's tests by prefix) and an "AC → tests" summary at
  the end of the run (`pytest_terminal_summary`); the markers are already registered in M0.1. `test-writer` owns this
  file and commits it in step 3 of `/task` (the implementer may not write to `tests/`). The implementer does the
  import-linter part, which provides the red step.
- `import-linter` in dev dependencies and contracts in `pyproject.toml` following the layer table in `CLAUDE.md`
  (`forbidden`, `independence` for `checks`/`scraper`, `layers` for `cli` > `pipeline`), including `domain`
  ([ADR-0001](../docs/adr/0001-shared-domain-layer.md)) and `config`
  ([ADR-0002](../docs/adr/0002-config-owns-jobs-schema.md)).
- import-linter settings: `include_external_packages = true` (needed to forbid `selenium`) and
  `root_packages = ["webpulse", "dashboard"]`.
- Create a minimal `dashboard/app.py` with only a docstring, so that the `dashboard` root resolves and its contract is
  enforced from the start. The deliberate-violation test for the dashboard contract uses a file under `dashboard/pages/`.
  Put `__init__.py` in both `dashboard/` and `dashboard/pages/` or in neither: with it only in `dashboard/`,
  import-linter silently skips the pages.
- `scoring.py` and `sitemap.py` get their own row in the layer table: they import only `config` and `domain`.
- Check that the hooks from `.claude/` work: `guard_paths.py` blocks writes outside the allowed paths, `ruff_on_edit.py` formats `.py`.
- **Done when:** `pytest --req M0.5` selects only this task's tests; there is one deliberate-violation test per contract (for example, a `selenium` import in `storage/` makes `lint-imports` fail).

---

## M1. Browser layer (~6 h)

### M1.1 BrowserFactory — 2 h
**Depends on:** M0.3  
**Decide before:** ADR-C, viewports and page identity (L1), see [plan review M0](../docs/arch/plan-M0.md).
- `create_driver(config, viewport) -> WebDriver`: Chrome options (headless=new, `--disable-gpu`, `--no-sandbox` in Docker, language, user-agent `WebPulse/x.y`).
- Local mode (Selenium Manager) and remote (`webdriver.Remote`).
- Capability `goog:loggingPrefs` = `{"browser": "ALL", "performance": "ALL"}`.
- Window size set by viewport; for mobile — `mobileEmulation` (deviceMetrics + UA).
- Timeouts: page load, script.
- Context manager `browser_session(...)` that guarantees `driver.quit()`.
- **Done when:** an integration test opens `demo_site/index.html` locally in headless mode and reads `title`.

### M1.2 Wait utilities — 2 h
**Depends on:** M1.1
- `wait_for_ready_state(driver, timeout)`.
- `wait_for_dom_stable(driver, quiet_ms, timeout)` based on `MutationObserver` + `execute_async_script`.
- `wait_for_selector(driver, css, timeout)` — a wrapper over `WebDriverWait` + `EC`.
- Ban on `time.sleep` in `src/` (a ruff rule or grep in CI).
- **Done when:** a test on a page that renders content after 1 s passes without `sleep`.

### M1.3 CDP helpers — 1.5 h
**Depends on:** M1.1
- `full_page_screenshot(driver) -> bytes` through `Page.getLayoutMetrics` + `Page.captureScreenshot(captureBeyondViewport=True)`.
- `inject_on_new_document(driver, js)` through `Page.addScriptToEvaluateOnNewDocument`.
- Fallback for the Remote driver (CDP through Grid or a regular `save_screenshot`).
- **Done when:** a screenshot of a long page has a height > the window height.

### M1.4 Retry and resilience — 0.5 h
- A retry decorator for `TimeoutException`, `WebDriverException` (session crashed) with driver re-creation.
- **Done when:** a test with a mock that fails twice passes on the third attempt.

---

## M2. Crawler and dynamic content (~10 h)

### M2.1 URL normalisation and Frontier — 2 h
**Depends on:** M0.3
- `normalize_url` (in `webpulse/domain/`, [ADR-0001](../docs/adr/0001-shared-domain-layer.md)): lowercase the host, remove the `#` fragment, sort the query, remove tracking parameters (`utm_*`), handle the trailing slash.
- `Frontier`: a queue of `(url, depth)`, a set of seen URLs, domain filter, include/exclude (glob/regex), `max_pages`/`max_depth` limits, thread safety.
- **Done when:** parametrised unit tests for ≥ 15 normalisation and filtering cases.

### M2.2 robots.txt and rate limit — 1 h
**Depends on:** M2.1
- Loading and caching `robots.txt` (`urllib.robotparser`), checking `can_fetch` for our UA, honouring `Crawl-delay`.
- Rate limiter (minimum interval between requests per domain).
- **Done when:** URLs disallowed in robots do not get into the queue (test with pytest-httpserver).

### M2.3 PageSnapshot and PageLoader — 2.5 h
**Depends on:** M1.2  
**Decide before:** ADR-D, the pre-load hook for checks (L2), see [plan review M0](../docs/arch/plan-M0.md).
- `PageSnapshot` (dataclass in `webpulse/domain/`): requested_url, final_url, status_code, title, html, links (href + text + selector), console_entries, nav_timing, resources, viewport, load_ms, timestamp.
- `PageLoader.load(driver, url) -> PageSnapshot`: `get` → wait → collect data with a single `execute_script` (to reduce the number of round-trips).
- Status code through `PerformanceNavigationTiming.responseStatus`, fallback through the performance log.
- **Done when:** the snapshot for `demo_site/index.html` contains all expected links and status 200, for a non-existent page — 404.

### M2.4 Infinite scroll and "Load more" — 2 h
**Depends on:** M2.3
- Config options: `scroll: {enabled, max_scrolls, item_selector}` (`ScrollConfig` in `config/datasets.py`, [ADR-0002](../docs/adr/0002-config-owns-jobs-schema.md)), `load_more_selector`, `max_clicks`.
- The algorithm described in `02-architecture.md` (decision 3).
- **Done when:** on `demo_site/infinite-scroll.html` (and on quotes.toscrape.com/scroll in a manual test) all elements are collected, not just the first batch.

### M2.5 Crawl loop — 1.5 h
**Depends on:** M2.1, M2.2, M2.3
- `Crawler.run()`: takes from the Frontier → `PageLoader` → passes the snapshot to the checks pipeline (stub) → adds new links to the Frontier.
- Page errors (timeout, crash) are handled as an `Issue` of type `page_load_failed`, the crawl continues.
- `Issue` and `Severity` are added to `webpulse/domain/` here, as this is the first task that needs them.
- Progress callbacks for the CLI.
- **Done when:** a crawl of `demo_site` with `max_depth=2` finds every page exactly once.

### M2.6 Login by a YAML scenario — 1 h
**Depends on:** M2.5
- Steps: `goto`, `fill {selector, value | env}`, `click`, `wait_for`. Secrets only from env.
- Login once per driver, then session cookies.
- **Done when:** a crawl of `demo_site` with login reaches `account.html`, without login it does not. Manual check on quotes.toscrape.com/login.

---

## M3. Checks (~14 h)

### M3.1 Base interface and registry — 1.5 h
**Depends on:** M2.3  
**Decide before:** the rest of ADR-D, run context and run-level checks (L3), see [plan review M0](../docs/arch/plan-M0.md).
- `MetricValue` and `CheckResult` in `webpulse/domain/` (next to `Severity` and `Issue`); `Check` (Protocol) in `checks/base.py`.
- `registry`: registration through a decorator, selection by a list from the config.
- `ChecksPipeline.run(snapshot, driver)` isolates errors of an individual check (a check crash → issue `check_failed`, the rest keep working).
- **Done when:** a unit test with fake checks, one of which raises an exception.

### M3.2 Check: console — 1.5 h
**Depends on:** M3.1, M1.3
- Injection of a `window.onerror` / `unhandledrejection` collector before the page loads.
- Merging with `driver.get_log("browser")`, deduplication.
- Mapping: `SEVERE` / uncaught → `major`, `WARNING` → `minor`. Ignore list (regexes) in the config.
- **Done when:** `demo_site/js-errors.html` (syntax error, throw in setTimeout, rejected promise, console.error) → 4 issues.

### M3.3 Check: links — 3 h
**Depends on:** M3.1
- Collecting links (`a[href]`, `img[src]`, `script[src]`, `link[href]`) from all snapshots, deduplication.
- `LinkChecker` on `httpx.AsyncClient`: HEAD, fallback to GET on 405/403, semaphore (concurrency 10), timeout, redirect counting.
- Skipping `mailto:`, `tel:`, `javascript:`, anchors; optionally internal links only.
- Result: a `LinkCheck` (type in `webpulse/domain/`) for each URL + issues `broken_link` (critical for internal, major for external), `redirect_chain` (> 2 redirects, minor).
- **Done when:** a test with pytest-httpserver (200, 301→200, 404, 500, timeout) and on `demo_site/broken-links.html`.

### M3.4 Check: performance — 2.5 h
**Depends on:** M3.1
- Metrics: TTFB, FCP, DOMContentLoaded, Load, LCP (`PerformanceObserver` buffered, `largest-contentful-paint`), CLS (`layout-shift`), number of requests, transfer size, heaviest resources (top 5).
- Thresholds (Core Web Vitals) in the config → issues `slow_lcp`, `high_cls`, `heavy_page`.
- **Done when:** `demo_site/slow.html` (large image + delay) produces the issue `slow_lcp`, and `index.html` does not.

### M3.5 Check: SEO — 1.5 h
**Depends on:** M3.1
- title (present, length 10–60), meta description (50–160), exactly one `h1`, `html[lang]`, canonical, `img` without `alt`, `noindex`.
- Checked on the HTML snapshot (through `lxml`/`selectolax`), without a live driver, so it is quick to test.
- **Done when:** unit tests on HTML fixtures for every rule.

### M3.6 Check: screenshot — 1 h
**Depends on:** M3.1, M1.3
- Full-page PNG → `artifacts/<run_id>/<page_hash>_<viewport>.png`, compression (Pillow, width ≤ 1280 for the thumbnail).
- **Done when:** the files are created, the path is written to the result.

### M3.7 Check: accessibility (axe-core) — 2 h
**Depends on:** M3.1
- Vendored `axe.min.js` (record the version in the README).
- `execute_async_script` with `axe.run(document, {runOnly: [wcag2a, wcag2aa]})`.
- Mapping impact (`critical/serious/moderate/minor`) → Severity, selector from `nodes[].target`, `helpUrl`.
- **Done when:** `demo_site/a11y-problems.html` (low contrast, input without label, img without alt, button without text) → ≥ 4 different violations.

### M3.8 Scoring — 1 h
**Depends on:** M3.2–M3.5
- Category score = 100 − Σ(penalty by severity), floored at 0; for performance — interpolation over thresholds (as in Lighthouse).
- The total score is weighted; weights in the config.
- **Done when:** unit tests for boundary cases (0 issues → 100, many critical → 0).

---

## M4. Data storage (~6.5 h)

### M4.1 SQLAlchemy models — 2 h
**Depends on:** M3.1  
**Decide before:** `run_id` and nullable `page_id` for run-level issues and metrics (L4), see [plan review M0](../docs/arch/plan-M0.md).
- Models from `02-architecture.md`, indexes (`run_id`, `fingerprint`, `severity`), cascading deletes.
- `get_engine(url)`: SQLite (WAL mode) / Postgres.
- **Done when:** `Base.metadata.create_all` in a test on in-memory SQLite.

### M4.2 Alembic — 1 h
**Depends on:** M4.1  
**Decide before:** how `db upgrade` works outside a repository checkout (L7), see [plan review M0](../docs/arch/plan-M0.md).
- Initialisation, first migration, the command `webpulse db upgrade`.
- **Done when:** `upgrade` → `downgrade` → `upgrade` passes on SQLite and Postgres (in CI through a service container).

### M4.3 Repository — 2 h
**Depends on:** M4.1
- `create_run`, `save_page_result` (batch insert), `finish_run`, `list_runs(site)`, `get_run_issues(run_id, filters)`, `get_page_details`, `get_metrics_timeseries(site, metric)`.
- Issue fingerprint on save (`domain.fingerprint`, which uses `domain.normalize_url`).
- **Done when:** unit tests for every method.

### M4.4 Pipeline runner (orchestrator) — 1.5 h
**Depends on:** M2.5, M3.8, M4.3
- Built as a pipeline of stages from the start: `Stage` (Protocol), `RunContext`, `PageSnapshot` consumers (see `02-architecture.md`, "Operating modes").
- This task implements the stages `discover`, `audit`, `links`, `report`; `scrape` is added in M10.6, the rest in M11.
- Ties together: config → run → crawler + checks → link check → scoring → finish (or `failed` with a reason).
- Graceful stop on Ctrl+C: save what has already been collected, mark the run as `interrupted`.
- **Done when:** E2E test: an audit of `demo_site` → the database has the run, pages, issues, scores.

---

## M5. CLI and reports (~7 h)

### M5.1 CLI — 2 h
**Depends on:** M4.4  
**Decide before:** how `dashboard` and `db upgrade` work outside a repository checkout (L7), see [plan review M0](../docs/arch/plan-M0.md).
- Basic commands; the general `webpulse run` with jobs and presets is in M11.2.
- `webpulse audit URL [--config] [--max-pages] [--depth] [--viewport] [--checks] [--headless/--headed] [--remote URL] [--fail-on critical|major] [--report html,json] [--out DIR]`
- `webpulse runs list`, `webpulse report RUN_ID`, `webpulse db upgrade`, `webpulse dashboard`.
- Rich: crawl progress bar, summary table (scores by category, top 10 issues).
- Exit code: 0 — ok, 1 — there are issues ≥ `--fail-on`, 2 — run error.
- **Done when:** tests through `typer.testing.CliRunner` (help, invalid arguments, exit codes).

### M5.2 HTML report — 3 h
**Depends on:** M4.3
- One self-contained HTML (inline CSS, thumbnails in base64 or in a folder next to it).
- Sections: header (site, date, duration, total score), scores by category, issues table with a filter in plain JS, list of pages with metrics, broken links (source → target → status).
- **Done when:** the report for `demo_site` opens in a browser, the filter works; a snapshot test of the HTML structure.

### M5.3 JSON export — 1 h
- A stable schema (pydantic model `ReportSchema`), schema version in the `schema_version` field.
- **Done when:** the JSON validates against the schema; there is an example in `docs/`.

### M5.4 GitHub Action / CI recipe — 1 h
- An example workflow that runs WebPulse against staging and attaches the report as an artifact.
- **Done when:** the recipe is documented and runs on `demo_site` in our own CI.

---

## M6. Streamlit dashboard (~9 h)

### M6.1 Skeleton and data access — 1.5 h
**Depends on:** M4.3
- Build on `dashboard/app.py` from M0.5: multipage structure, site selection in the sidebar.
- Data layer: functions that return a `pandas.DataFrame` from the repository, `st.cache_data` with a TTL.
- **Done when:** `webpulse dashboard` opens the app with a list of sites.

### M6.2 "Runs" page — 2 h
- KPI tiles for the latest run (total score + delta to the previous one, number of pages, critical issues).
- Line chart of scores over time (total + by category).
- Runs table (date, duration, pages, score, status).
- **Done when:** after 3 audit runs the chart shows 3 points.

### M6.3 "Issues" page — 2 h
- Filters: run, check, severity, URL contains; text search.
- Grouping "issue type → number of pages" (bar chart) + a detailed table with a link to documentation.
- Export of the filtered data to CSV.
- **Done when:** filters can be combined, the CSV matches the table.

### M6.4 "Page details" page — 1.5 h
- Page selection → metrics (TTFB, LCP, CLS...), issues, screenshots per viewport in tabs.
- History of this page's metrics across runs.
- **Done when:** desktop/mobile screenshots are displayed side by side.

### M6.5 "Compare" page — 2 h
**Depends on:** M4.3
- `analytics/compare.py`: through the fingerprint → new, fixed and unchanged issues; metric deltas per page (pandas merge).
- UI: selection of two runs, three tables, "top regressions" by LCP.
- **Done when:** unit tests for `compare.py` on synthetic DataFrames.

### M6.6 — cancelled, replaced by M12.5
The run button in the dashboard is done through the Prefect client, without our own `run_requests` queue.

---

## M7. Docker, Grid, parallelism (~6 h)

### M7.1 Dockerfile — 1.5 h
- Multi-stage with uv, non-root user, no browser in the image (the browser is in Grid).
- **Done when:** `docker build` < 300 MB, `docker run webpulse --help` works.

### M7.2 Compose: Grid + Postgres + dashboard + demo-site — 2 h
**Depends on:** M7.1, M4.2
- Services from `02-architecture.md`, healthchecks, `depends_on: condition: service_healthy`, volumes for artifacts and the database.
- `make up` / `make demo` — bring everything up and run a demo audit.
- **Done when:** from scratch, `docker compose up` → the dashboard on :8501 shows the demo audit results.

### M7.3 Driver pool and parallel crawl — 2.5 h
**Depends on:** M2.5, M1.4
- `BrowserPool(size)` on `queue.Queue`, `ThreadPoolExecutor(size)`, thread-safe Frontier and saving (one database session per thread).
- The `--workers N` parameter.
- **Done when:** a crawl of 50 pages with `--workers 4` on a Grid with 2 nodes is at least 2.5× faster than with 1 (record the benchmark in the README).

### M7.4 — cancelled, replaced by M12.2
Schedule and worker are provided by Prefect (milestone M12), APScheduler is not used.

---

## M8. Tests and CI (~8 h)

### M8.1 Demo site with deliberate bugs — 2 h
- Static pages from `02-architecture.md`, each with a clearly documented set of "expected" problems (`demo_site/EXPECTED.md`).
- The demo shop for the scraper (`demo_site/shop/`) is a separate task, M10.7.
- A pytest fixture that starts `http.server` in a background thread on a free port.
- **Done when:** the fixture works locally and in CI.

### M8.2 Integration tests — 2.5 h
**Depends on:** M8.1, M4.4
- The marker `@pytest.mark.integration`, headless Chrome.
- Golden test: an audit of `demo_site` → the set of (check, code, url) matches `EXPECTED.md` (as a list fixture).
- **Done when:** `pytest -m integration` is green locally.

### M8.3 CI with a browser — 1.5 h
**Depends on:** M8.2
- Job `unit` (fast) + job `integration` (`browser-actions/setup-chrome` or the service `selenium/standalone-chrome`).
- Coverage ≥ 80% for `src/` (without `dashboard/`), report to Codecov or a badge.
- Artifacts: the demo audit HTML report + screenshots on test failure.
- **Done when:** both jobs are green, badges in the README.

### M8.4 Dashboard tests — 1 h
- `streamlit.testing.v1.AppTest`: pages render without exceptions on a test database.
- **Done when:** a test for every page.

### M8.5 Browser matrix — 1 h
- Firefox support in BrowserFactory (without CDP features, with graceful degradation), a chrome/firefox CI matrix for integration tests.
- **Done when:** integration tests are green in both browsers (with `skip` for CDP-only checks).

---

## M9. Portfolio presentation (~5 h)

Details are in [04-portfolio.md](04-portfolio.md).

### M9.1 README — 2 h
### M9.2 Demo GIF and screenshots — 1 h
### M9.3 Sample report on GitHub Pages — 1 h
### M9.4 v1.0 release + CHANGELOG — 1 h

---

## M10. Data scraper (~25.5 h)

Architecture: `02-architecture.md`, decisions 8 (dataset config) and 9 (scraper).

### M10.1 Dataset schema — 2 h
**Depends on:** M0.3
- In `config/datasets.py` ([ADR-0002](../docs/adr/0002-config-owns-jobs-schema.md)): pydantic models `Dataset` (match, item_selector, key, fields, required, scroll, load_more, min_fill_rate) and `Field`
  (selector, attr, source=`text|attr|html|page_url|page_title`, many, regex, contains, map, type, default).
- The root `datasets` mapping is now validated with these models (`ScrollConfig` already exists since M2.4).
- Validation: `key` and `required` refer to existing fields, the regex compiles, `match` is a valid glob/regex.
- **Done when:** unit tests for valid and invalid dataset descriptions with human-readable error messages.

### M10.2 Transformations and types — 2 h
**Depends on:** M10.1
- Chain: raw text → strip/whitespace normalisation → regex → map → contains → type conversion.
- Types: `str`, `int`, `float`, `price` (amount + currency, `price-parser`), `bool`, `date` (`dateparser`), `url` (made absolute relative to the page), `list[...]` for `many: true`.
- A conversion error does not fail the record: the field becomes `null`, the error goes to the validation log.
- **Done when:** parametrised tests for ≥ 25 cases (`"£51.77"`, `"1 234,50 грн"`, `"In stock (22 available)"`, relative URLs...).

### M10.3 Extractor — 3 h
**Depends on:** M10.2
- `extract(snapshot, dataset) -> list[Item]` (`Item` in `webpulse/domain/`) on `selectolax` over rendered HTML.
- Modes: a list of records (`item_selector` finds N roots) and one page = one record.
- Fields relative to the record root; `source: page_url` / `page_title` — from the snapshot metadata.
- Record key: the value of the `key` field, or a hash of all fields if there is no key.
- **Done when:** tests on HTML fixtures from books.toscrape.com and quotes.toscrape.com (saved locally), including `many: true` for tags.

### M10.4 Record validation and self-monitoring — 1.5 h
**Depends on:** M10.3, M3.1
- A dynamic pydantic model from the field descriptions (`create_model`), records without `required` fields are rejected.
- Dataset metrics: number of records per page, fill rate of each field, number of rejected records.
- Issues and metrics use the `webpulse/domain/` types; `scraper` does not import `checks`.
- Issues: `scraper_selector_broken` (the page fits `match` but has 0 records), `scraper_low_fill_rate` (a field is filled less than `min_fill_rate`), `scraper_validation_failed`.
- **Done when:** a markup change in a fixture (renamed class) produces `scraper_selector_broken`.

### M10.5 Record storage — 2 h
**Depends on:** M10.3, M4.1
- The `ScrapedItem` model (see `02-architecture.md`), indexes `(dataset, item_key)`, `(run_id, dataset)`, an Alembic migration.
- Repository: `save_items` (batch, deduplication within a run by `item_key`), `get_items(run, dataset, filters)`, `get_item_history(dataset, key)`.
- **Done when:** unit tests; writing the same key again in one run does not create a duplicate.

### M10.6 The `scrape` stage in the pipeline — 1.5 h
**Depends on:** M10.4, M10.5, M4.4, M2.4  
**Decide before:** what this task is accepted through, as `webpulse run` appears in M11.2 (L6), see [plan review M0](../docs/arch/plan-M0.md).
- A `PageSnapshot` consumer: for each dataset whose `match` fits the URL, it calls the extractor.
- Scroll and "Load more" settings from the dataset are applied in `PageLoader` before the HTML snapshot.
- If a run has both `audit` and `scrape`, the page is opened once (verify with a `driver.get` counter in a test).
- **Done when:** `webpulse run --stages discover,audit,scrape` on the demo site saves both issues and records in one crawl.

### M10.7 Demo shop and scraper golden tests — 2.5 h
**Depends on:** M8.1
- `demo_site/shop/v1/`: a catalogue with pagination (3 pages), product pages, a list with infinite scroll, JSON-LD `Product` on product pages, several "tricky" cases (discounted price, product without a rating, relative image links).
- `demo_site/shop/v2/`: the same structure, but with changed prices, one product gone, one new.
- `expected_items.json` for v1 and v2.
- **Done when:** integration test: scrape v1 → the records match `expected_items.json` exactly.

### M10.8 Dataset export — 1.5 h
**Depends on:** M10.5  
**Decide before:** where export lives, as `scraper` must not read `storage` (L5), see [plan review M0](../docs/arch/plan-M0.md).
- `webpulse export --job J --dataset D [--run RUN_ID|latest] --format csv|json|parquet [-o FILE]`.
- The `report` stage automatically exports the datasets listed in the job's `export:`.
- Flattening nested fields (`price.amount`, `price.currency`) into columns for CSV.
- **Done when:** the exported CSV opens in pandas with correct column types.

### M10.9 Dashboard: "Data" page — 2 h
**Depends on:** M10.5, M6.1
- Selection of job / dataset / run, a records table (`st.dataframe` with search), filters by field.
- Automatic charts by field type: distribution of numeric fields (histogram), top values of categorical ones (bar).
- Fill rate per field (shows the scraper's "health"), a CSV download button.
- **Done when:** for the `books` dataset the table, price histogram and fill rate are visible.

### M10.10 Data changes between runs — 2.5 h
**Depends on:** M10.5, M10.7
- `analytics/data_diff.py` (pandas): new, removed and changed records; for changed ones — which fields and by how much (absolute and in %).
- History of a field's value for one record (product price over time).
- A "Changes" tab on the "Data" page + a price history chart for the selected product.
- **Done when:** scraping `shop/v1`, then `shop/v2` → the diff exactly matches the difference between the v1 and v2 `expected_items.json`.

### M10.11 Automatic structured data extraction — 1.5 h
**Depends on:** M10.3
- `from_structured_data: Product | Article | Event | ...` through `extruct` (JSON-LD, microdata), without CSS selectors.
- Can be combined: base fields from schema.org + additional fields through selectors.
- **Done when:** the `products_auto` dataset on `shop/v1` collects the same names and prices as the selector-based dataset.

### M10.12 Actions before extraction — 1.5 h
**Depends on:** M10.6
- `actions:` in a dataset: `click {selector}`, `wait_for {selector}`, `scroll_to {selector}`, `select {selector, value}`.
- Executed in the live driver, after which a new HTML snapshot is taken.
- **Done when:** on a demo page with a description hidden in a tab, the `description` field is filled only with `actions`.

### M10.13 Browserless mode (`renderer: http`) — 2 h
**Depends on:** M10.6, M2.3
- An alternative `PageLoader` on httpx: the same `PageSnapshot`, but without console and performance (the `audit` stage is forbidden by validation in this mode).
- **Done when:** scraping `shop/v1` in both modes gives identical records; a speed benchmark in the README.

---

## M11. Run modes: jobs, presets, notifications (~15 h)

Architecture: `02-architecture.md`, "Operating modes" and decision 8.

### M11.1 Jobs, stages and presets in the config — 2 h
**Depends on:** M0.3, M4.4
- pydantic model `Job` in `config/jobs.py`, replacing the raw `jobs` mapping (preset or stages, start_url or urls, datasets, checks, export, fail_on, schedule, notify) inheriting from `defaults`.
- Preset registry (`presets.py`); at first `audit`, `scrape`, `full` are available (only with stages already implemented), the rest are added in M11.5–M11.8.
- Checks that need the preset registry stay in `pipeline` ([ADR-0002](../docs/adr/0002-config-owns-jobs-schema.md)).
- Validation: unknown stage, `scrape` without datasets, `audit` with `renderer: http`, a reference to a non-existent dataset — clear errors with the job name.
- **Done when:** unit tests for presets, manual stages and every validation error.

### M11.2 CLI `run` and shortcuts — 2 h
**Depends on:** M11.1, M5.1
- `webpulse run JOB`, `webpulse run --preset P --url U [--dataset D ...]`, `webpulse run --stages a,b,c --url U`.
- Shortcuts: `webpulse audit URL`, `webpulse scrape URL -d D [-o FILE]` (based on presets).
- `--dry-run`: shows stages, datasets, checks and, for the first N found URLs, which datasets will match them (without a browser, by `match` only).
- `webpulse jobs list` — the list of jobs from the config.
- **Done when:** tests through `CliRunner` for every way of running and for `--dry-run`.

### M11.3 Preset tests — 1.5 h
**Depends on:** M11.2, M10.7
- Integration matrix: each available preset on `demo_site` → the expected set of stages was executed, the needed database tables are filled, the others are empty.
- **Done when:** the matrix is green in CI.

### M11.4 The `diff` stage — 1.5 h
**Depends on:** M6.5, M10.10  
**Decide before:** where `RunDiff` lives, as `reports` and `notify` must not import `pipeline` (ADR needed), see [M0.1 architecture review](../docs/tasks/M0.1/arch-review.md).
- Finds the previous successful `Run` of the same job and combines into a `RunDiff`: new and fixed issues, score deltas, data changes.
- The result goes into the report (a "What changed" section) and into `notify`.
- **Done when:** two runs on `shop/v1` and `shop/v2` give a `RunDiff` with the expected changes.

### M11.5 The `discover` preset and sitemap — 2 h
**Depends on:** M11.1
- Export of found URLs (CSV: url, depth, status, parent) and a site tree in the report.
- `sitemap.xml` generation from the crawl.
- `--sitemap-compare`: comparison with the site's existing `sitemap.xml` → pages missing from the sitemap, and sitemap entries unreachable from navigation (orphan pages).
- **Done when:** on the demo site with a deliberately incomplete `sitemap.xml` both types of discrepancy are found.

### M11.6 The `monitor` preset — 1.5 h
**Depends on:** M11.1
- A fixed `urls:` list without crawling, fast checks only (status, console, LCP), short timeouts.
- Compact output and exit codes suitable for cron / uptime monitoring.
- **Done when:** `monitor` on 5 demo site URLs completes in < 30 s.

### M11.7 The `snapshot` preset — 1.5 h
**Depends on:** M3.6, M11.1
- Screenshots of all pages in all viewports, a ZIP archive and an HTML gallery (a grid of thumbnails with a viewport filter).
- **Done when:** the gallery for the demo site opens and shows desktop/mobile side by side.

### M11.8 The `notify` stage and the `watch` preset — 3 h
**Depends on:** M11.4
- Rules: `new_issues {min_severity}`, `score_drop {category, min_points}`, `field_changed {dataset, field, min_change_pct}`, `items_added / items_removed`, `scraper_broken`, `run_failed`.
- Channels: Telegram Bot API, generic webhook (JSON), a log file for tests. Tokens only from env.
- Anti-spam: one message per run with grouped changes.
- The `watch` preset = discover(urls) → scrape → diff → notify.
- **Done when:** `watch` on `shop/v1` → `shop/v2` sends one message about a price drop (checked through a mock webhook server).

---

## M12. Run orchestration: Prefect (~10 h)

Why: schedule, a queue of manual runs, retries, history and logs in a UI instead of our own APScheduler worker
(M7.4 and M6.6 are cancelled). Prefect 3 is an **optional** dependency `webpulse[prefect]`: `webpulse run` works without it too.

Rules that must not be broken:
- job = `@flow`, pipeline stage = `@task`; **pages do not become separate tasks** — the crawl stays inside a stage with `BrowserPool` (M7.3), otherwise every page would open its own browser;
- Prefect calls the same `pipeline.runner` as the CLI; business logic is not duplicated in `orchestration/`;
- the `orchestration` layer depends on `pipeline` and `config`, and nothing depends on it except `cli` (import-linter contract).

### M12.1 Prefect flow for a job — 2.5 h
**Depends on:** M11.2, M4.4
- `webpulse/orchestration/prefect_flows.py`: `job_flow(job_name)` — a `@flow`, stages with `RunContext` wrapped in `@task` (task name = stage name).
- Logging bridge: WebPulse logs are visible in the Prefect UI (`get_run_logger` or a handler).
- `Run.orchestrator_run_id` — the flow run id in Prefect (a new column + an Alembic migration).
- Optional extra `webpulse[prefect]`; without it, importing `orchestration` gives a clear error, and `webpulse run` works as before.
- **Done when:** `job_flow("demo-audit")` locally (ephemeral Prefect) creates a run in the database with the same issues as `webpulse run demo-audit`.

### M12.2 Deployments from `jobs.yaml` — 2 h
**Depends on:** M12.1, M11.1
- `webpulse prefect deploy [--jobs jobs.yaml]`: for each job with a `schedule:` field (cron) creates or updates a deployment; a job without `schedule:` gets a deployment without a schedule (manual runs only).
- Synchronisation: deployments of jobs that are no longer in the config are deleted (with `--prune`) or shown as stale.
- **Done when:** a test for the mapping job → deployment parameters; manual check: an "every 5 min" schedule creates runs, visible both in the Prefect UI and in the dashboard.

### M12.3 Limits, retries, timeouts, idempotency — 1.5 h
**Depends on:** M12.1, M7.3
- Global concurrency limit `selenium-sessions` = number of Grid slots; stages with a browser hold a slot for the whole crawl.
- The same job does not start again while the previous run is working (concurrency limit at the deployment level).
- Retries only for stages that are safe to repeat (`report`, `notify`, `links`); `scrape` and `audit` — no automatic retry, so as not to duplicate records; a flow timeout from `max_duration`.
- Repeating a flow run does not create a second `Run` in the database (key: `orchestrator_run_id`).
- **Done when:** test: two simultaneous runs of one job → the second waits; repeating a failed flow does not duplicate `Run` and `ScrapedItem`.

### M12.4 Compose: prefect-server and prefect-worker — 1.5 h
**Depends on:** M7.2, M12.2
- Services `prefect-server` (UI on :4200, database — a separate schema in the same Postgres) and `prefect-worker` (process work pool, the WebPulse image with the `prefect` extra).
- Healthchecks, `depends_on`, a one-shot `prefect-deploy` after `migrate`.
- **Done when:** `docker compose up` from scratch → the Prefect UI has the deployments from `jobs.example.yaml`, a manual run makes it to the dashboard.

### M12.5 "Run" button in the dashboard — 1 h
**Depends on:** M12.4, M6.2
- Form: a job from the config (or preset + URL, limits, checks, datasets) → `run_deployment` through the Prefect client.
- The flow run status updates automatically, with a link to the flow run in the Prefect UI next to it; a filter of the runs list by job and preset.
- Without Prefect the button is hidden, with an explanation.
- **Done when:** a run started from the UI appears in the runs list after it finishes.

### M12.6 Orchestration tests — 1.5 h
**Depends on:** M12.1–M12.5
- Unit and integration tests with `prefect_test_harness` (without an external server).
- Compose smoke test in CI (a separate job, started manually or by a label): bring up the stack → run the demo audit deployment → wait for `Completed`.
- **Done when:** `pytest -m prefect` is green; the smoke test passes.

---

## Execution order

All tasks are done one after another (`/task <ID>`). There is no MVP split.
After the last task of a milestone — `/milestone M<n>` (closing the milestone and tag `m<n>`); before the first task of a milestone — `/milestone M<n> --open`.
Between tasks and milestones — `/clear` (see `05-dev-workflow.md`).
The order differs from the numbering where a task is needed earlier (the demo site M8.1 comes right after M1, because everything else is developed on it).

```
M0.1 → M0.2 → M0.5 → M0.3 → M0.4                                   ⏹ /milestone M0
M1.1 → M1.2 → M1.3 → M1.4                                          ⏹ /milestone M1
M8.1  (demo site early, M8 is closed later)
M2.1 → M2.2 → M2.3 → M2.4 → M2.5 → M2.6                            ⏹ /milestone M2
M3.1 → M3.5 → M3.2 → M3.4 → M3.3 → M3.6 → M3.7 → M3.8              ⏹ /milestone M3
M4.1 → M4.2 → M4.3 → M4.4                                          ⏹ /milestone M4
M5.1 → M5.2 → M5.3 → M8.2 → M8.3 → M5.4                            ⏹ /milestone M5
M6.1 → M6.2 → M6.3 → M6.4 → M6.5 → M8.4 → M8.5                     ⏹ /milestone M6, /milestone M8
M10.1 → M10.2 → M10.3 → M10.4 → M10.5 → M10.7 → M10.6
      → M10.8 → M10.9 → M10.10 → M10.11 → M10.12 → M10.13          ⏹ /milestone M10
M11.1 → M11.2 → M11.3 → M11.4 → M11.5 → M11.6 → M11.7 → M11.8      ⏹ /milestone M11
M7.1 → M7.2 → M7.3                                                 ⏹ /milestone M7
M12.1 → M12.2 → M12.3 → M12.4 → M12.5 → M12.6                      ⏹ /milestone M12
M9.1 → M9.2 → M9.3 → M9.4                                          ⏹ /milestone M9 → tag v1.0.0
```

Why this way:
- M5.4 (CI recipe) comes after M8.3, because it runs in our own CI with a browser;
- M8.4 (dashboard tests) — after the M6 pages;
- M7 (Docker, Grid, parallelism) — before M12, because Prefect relies on Compose and `BrowserPool`;
- M9 — at the end, when there is something to show: the README, GIF and report reflect the finished product.

M6.6 and M7.4 are cancelled (replaced by M12.5 and M12.2) and are not part of the order.

## Where the estimates come from

Each task's estimate is expert judgement (not from historical data). Totals by milestone:

| Milestones | Hours |
|---|---|
| M0–M9 (auditor) | 77 h |
| M10 (scraper) | 25.5 h |
| M11 (run modes) | 15 h |
| M12 (Prefect) | 10 h |
| **Total** | **127.5 h** |

Assumptions:
- the developer already writes Python confidently and has worked with Selenium, pytest, SQLAlchemy;
- only "pure" time is counted: code, tests and debugging within the task;
- learning new tools, reviews, switching between tasks and large unforeseen problems are not included.

The riskiest tasks, whose estimates are most likely to grow:
- **M1.3, M7.2** — CDP through Selenium Grid (CDP works differently in remote mode);
- **M3.4** — correct LCP/CLS measurement in headless mode;
- **M8.2, M8.3** — flaky integration tests with a real browser in CI;
- **M7.3** — thread safety in a parallel crawl;
- **M10.2** — parsing prices and dates in different formats has many edge cases;
- **M12.3** — Grid session limits, retries and run idempotency in Prefect.

A realistic multiplier: ×1.5 for an experienced developer, ×2–2.5 if part of the stack has to be learned.
So the whole project will take ~190–320 h.

## Weekly plan (at ~12 h/week of "pure" time)

| Week | Tasks | Hours | Result |
|---|---|---|---|
| 1 | M0, M1, M8.1 | 13.5 | The browser opens the demo site, CI and the agent workflow work |
| 2 | M2 | 10 | The crawler crawls the demo site, scrolling, login |
| 3 | M3 | 14 | All checks + scores |
| 4 | M4, M5.1–M5.3 | 12.5 | `webpulse audit` writes to the database and generates an HTML/JSON report |
| 5 | M8.2, M8.3, M5.4, M6.1–M6.4 | 12 | Integration tests in CI, dashboard |
| 6 | M6.5, M8.4, M8.5, M10.1–M10.4 | 12.5 | Run comparison, Firefox, scraper core |
| 7 | M10.5–M10.10 | 12 | The scraper collects the demo shop, export, "Data" page, data changes |
| 8 | M10.11–M10.13, M11.1–M11.3 | 10.5 | JSON-LD, browserless mode, jobs and presets, `webpulse run` |
| 9 | M11.4–M11.8 | 9.5 | `diff`, `discover`, `monitor`, `snapshot`, `watch` and notifications |
| 10 | M7, M12.1–M12.2 | 10.5 | Docker Compose, Grid, parallelism, Prefect flow and schedule |
| 11 | M12.3–M12.6, M9 | 10.5 | Prefect in Compose, runs from the dashboard, README, demo, **v1.0.0 release** |

Total 127.5 h ≈ 11 weeks of "pure" time; with a realistic multiplier — 16–27 weeks.
