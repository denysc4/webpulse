# 02. Architecture

## Stack

| Layer | Technology | Why |
|---|---|---|
| Language / packages | Python 3.12, **uv** | Fast dependency management, lock file |
| Browser | **Selenium 4**, Chrome/Chromium (headless), Selenium Grid | The foundation of the project |
| HTTP link checking | **httpx** (async) | Hundreds of links quickly, without a browser |
| HTML parsing (scraper, SEO) | **selectolax** | Very fast CSS parser for rendered HTML |
| Price / date parsing | **price-parser**, **dateparser** | `"£51.77"` → `51.77 GBP`, `"2 days ago"` → date |
| Structured data | **extruct** | JSON-LD / microdata (schema.org) without selectors |
| Data export | pandas → CSV / JSON / **Parquet** (pyarrow) | Datasets for analysis |
| Notifications | httpx → Telegram Bot API / webhook | Alerts about regressions and data changes |
| URL / robots parsing | `urllib.parse`, `urllib.robotparser` | Standard library |
| Config | **pydantic-settings** + YAML | Config validation, env variables |
| CLI | **Typer** + **Rich** | Convenient CLI, progress bars, tables |
| Database | **SQLAlchemy 2.0** + **Alembic**; SQLite locally, PostgreSQL in Docker | ORM, migrations |
| Analytics | **pandas** | Aggregations for the dashboard and comparisons |
| Dashboard | **Streamlit** + **Plotly** | Fast interactive UI |
| Reports | **Jinja2** | Static HTML report |
| Accessibility | **axe-core** (vendored `axe.min.js`) | The industry standard for a11y checks |
| Orchestration | **Prefect 3** (optional extra `webpulse[prefect]`) | Schedule, manual runs from the UI, retries, Grid session limit, history and logs |
| Tests | **pytest**, pytest-cov, pytest-xdist, pytest-httpserver | Unit + integration tests |
| Quality | **ruff**, **mypy**, pre-commit | Linting, types |
| Infrastructure | **Docker Compose**, GitHub Actions | Reproducible runs and CI |

## High-level diagram

```mermaid
flowchart LR
    CLI["CLI: webpulse run / audit / scrape / discover"] --> Pipeline
    Prefect["Prefect: flow per job"] --> Pipeline
    Dashboard[Streamlit] -- "run job (run_deployment)" --> Prefect
    Config[(jobs.yaml)] --> Pipeline
    Pipeline[Pipeline runner] --> Crawler
    Crawler --> BrowserPool[Browser pool]
    BrowserPool --> Grid[(Selenium Grid / local Chrome)]
    Crawler -- PageSnapshot --> Consumers{{"Page consumers"}}
    Consumers --> Checks["audit: checks"]
    Consumers --> Scraper["scrape: extractors"]
    Consumers --> Shots["snapshot: screenshots"]
    Pipeline --> LinkChecker[links: httpx]
    Pipeline --> Notify[notify: Telegram / webhook]
    Checks --> Storage[(SQLite / Postgres)]
    Scraper --> Storage
    LinkChecker --> Storage
    Storage --> Dashboard
    Storage --> Reports[HTML / JSON / CSV / Parquet]
```

## Operating modes: stages and jobs

What to do is set in the configuration, not hard-coded. A run consists of **stages**:

| Stage | What it does | Needs a browser |
|---|---|---|
| `discover` | Site crawl: finds URLs (BFS) or takes a fixed `urls:` list | yes (or http) |
| `audit` | Quality checks on every page | yes |
| `scrape` | Data extraction by dataset rules | yes (or http) |
| `snapshot` | Screenshots of all pages in all viewports | yes |
| `links` | Checking all found links through httpx | no |
| `diff` | Comparison with the previous run of the same job (issues, metrics, data) | no |
| `report` | HTML report, JSON, dataset export | no |
| `notify` | Notifications by rules | no |

**Presets** (ready-made sets of stages):

| Preset | Stages | What for |
|---|---|---|
| `audit` | discover → audit → links → report | Quality audit (idea #4) |
| `scrape` | discover → scrape → report | Data collection (idea #5) |
| `full` | discover → audit + scrape + snapshot → links → diff → report → notify | Everything in one crawl |
| `discover` | discover → report | Site map: list of URLs, tree, comparison with `sitemap.xml` |
| `monitor` | discover(urls) → audit(fast checks) + scrape → diff → notify | Frequent monitoring of key pages without crawling |
| `snapshot` | discover → snapshot → report | Visual archive of the site before/after a deploy |
| `watch` | discover(urls) → scrape → diff → notify | Watching data changes (price, availability) |

**Important:** if one run includes `audit`, `scrape` and `snapshot`, each page is opened **once**.
All page "consumers" receive the same `PageSnapshot`. This is the main architectural idea: crawling is separate from processing.

Config validation checks stage dependencies (for example, `diff` without a previous run → a warning, not an error;
`scrape` without any dataset → an error) and shows the plan through `--dry-run`.

## Flow of a single run

1. `Pipeline` loads the job, validates the stages, creates a `Run` (status=`running`, job, stages, config snapshot
   made with `redacted_dump()`, so no secrets are stored).
2. `discover`: `Crawler` takes a URL from the queue (or from the `urls:` list) and opens the page in a browser from the pool.
3. `PageLoader` waits for rendering to finish, scrolls and clicks "Load more" if needed.
4. A `PageSnapshot` is collected: final URL, HTTP status, HTML, links, console logs, performance entries.
5. The `PageSnapshot` is passed to the active consumers:
   - `audit`: each `Check` returns a `CheckResult` (issues + metrics);
   - `scrape`: each `Dataset` whose `match` fits the URL extracts records;
   - `snapshot`: screenshots for each viewport.
6. New internal links are added to the queue (subject to depth, filters and robots).
7. After the crawl: `links` checks all unique links, `Scorer` calculates scores (if there was an `audit`).
8. `diff` compares with the previous successful `Run` of this job.
9. `report` generates reports and exports, `notify` sends alerts, `Run` → `finished`.
10. The CLI prints a summary and returns an exit code.

## Repository structure

```
webpulse/
├── pyproject.toml
├── uv.lock
├── compose.yaml
├── Dockerfile
├── alembic.ini
├── src/webpulse/
│   ├── __init__.py
│   ├── cli.py                     # Typer: run, audit, scrape, discover, export, report, dashboard, prefect deploy, db
│   ├── domain/                    # shared data types and pure functions, stdlib only (ADR-0001)
│   │   ├── snapshot.py            # dataclass PageSnapshot
│   │   ├── results.py             # Issue, Severity, MetricValue, CheckResult, LinkCheck
│   │   ├── items.py               # Item
│   │   └── urls.py                # normalize_url, fingerprint
│   ├── config/                    # pydantic models of the whole jobs.yaml schema (ADR-0002)
│   │   ├── browser.py             # BrowserConfig
│   │   ├── crawl.py               # CrawlConfig
│   │   ├── datasets.py            # Dataset, Field, ScrollConfig
│   │   ├── jobs.py                # Job
│   │   └── loader.py              # YAML loading and merging of settings
│   ├── pipeline/
│   │   ├── stages.py              # Protocol Stage, RunContext
│   │   ├── presets.py             # audit, scrape, full, discover, monitor, snapshot, watch
│   │   ├── runner.py              # runs the stages of one Run, hands PageSnapshot to consumers
│   │   └── diff.py                # comparison with the previous Run
│   ├── scraper/
│   │   ├── extractor.py           # CSS / attr / regex / JSON-LD → records
│   │   ├── transforms.py          # price, int, float, bool, date, map, regex, strip
│   │   ├── actions.py             # actions before extraction: click, wait, scroll
│   │   └── export.py              # CSV / JSON / Parquet
│   ├── sitemap.py                 # sitemap.xml generation and comparison
│   ├── notify/
│   │   ├── rules.py               # conditions: new critical, score drop, field change
│   │   ├── telegram.py
│   │   └── webhook.py
│   ├── browser/
│   │   ├── factory.py             # driver creation: local / remote, options, viewport
│   │   ├── pool.py                # driver pool for parallelism
│   │   ├── waits.py               # wait_for_dom_stable, wait_for_network_idle
│   │   └── cdp.py                 # full-page screenshot, network through CDP
│   ├── crawler/
│   │   ├── frontier.py            # URL queue, deduplication (normalize_url is in domain)
│   │   ├── robots.py
│   │   ├── loader.py              # PageLoader: rendering, scrolling, pagination
│   │   └── auth.py                # login by a YAML scenario
│   ├── checks/
│   │   ├── base.py                # Protocol Check (result types are in domain)
│   │   ├── registry.py            # registration and selection of checks
│   │   ├── links.py
│   │   ├── console.py
│   │   ├── performance.py
│   │   ├── accessibility.py
│   │   ├── seo.py
│   │   └── screenshot.py
│   ├── scoring.py
│   ├── storage/
│   │   ├── models.py              # SQLAlchemy models
│   │   ├── repository.py          # save and read methods
│   │   └── migrations/            # Alembic
│   ├── reports/
│   │   ├── html.py
│   │   ├── json_export.py
│   │   └── templates/report.html.j2
│   ├── analytics/
│   │   └── compare.py             # pandas: run comparison, trends
│   ├── orchestration/
│   │   └── prefect_flows.py       # @flow per job, @task per stage; deployments from jobs.yaml (M12)
│   └── vendor/axe.min.js
├── dashboard/
│   ├── app.py                     # Streamlit entrypoint
│   └── pages/
│       ├── 1_Runs.py
│       ├── 2_Issues.py
│       ├── 3_Page_details.py
│       ├── 4_Compare.py
│       └── 5_Data.py              # collected datasets, changes, record history
├── jobs.example.yaml              # example jobs for all presets
├── demo_site/                     # our own site with deliberate bugs
│   ├── shop/                      # demo shop for the scraper: catalogue, pagination, JSON-LD
│   │   ├── v1/ , v2/              # two versions with different prices (for diff tests)
│   │   └── expected_items.json    # reference for what the scraper must collect
│   ├── index.html
│   ├── broken-links.html
│   ├── js-errors.html
│   ├── slow.html
│   ├── a11y-problems.html
│   ├── infinite-scroll.html
│   └── login.html / account.html
└── tests/
    ├── unit/
    ├── integration/               # real headless Chrome against demo_site
    └── conftest.py
```

## Shared layer and configuration

- `webpulse.domain` holds `PageSnapshot`, `Issue`, `Severity`, `MetricValue`, `CheckResult`, the `LinkCheck` result,
  `Item`, `normalize_url` and `fingerprint`. It imports only the standard library and every package may import it;
  `checks` and `scraper` do not import `crawler` ([ADR-0001](../docs/adr/0001-shared-domain-layer.md)).
- `webpulse.config` owns the whole `jobs.yaml` schema, including datasets and jobs, and may import `domain`
  ([ADR-0002](../docs/adr/0002-config-owns-jobs-schema.md)).

## Data model

```mermaid
erDiagram
    Site ||--o{ Run : has
    Run ||--o{ Page : contains
    Page ||--o{ Issue : has
    Page ||--o{ Metric : has
    Page ||--o{ Screenshot : has
    Run ||--o{ LinkCheck : has
    Run ||--o{ ScrapedItem : collected
    Page ||--o{ ScrapedItem : source

    Site {
        int id PK
        string base_url
        string name
        datetime created_at
    }
    Run {
        int id PK
        int site_id FK
        string job_name
        json stages
        string orchestrator_run_id
        string status
        datetime started_at
        datetime finished_at
        json config
        float score_total
        json scores
    }
    Page {
        int id PK
        int run_id FK
        string url
        string final_url
        int status_code
        int depth
        string viewport
        float load_ms
    }
    Issue {
        int id PK
        int page_id FK
        string check_name
        string code
        string severity
        string message
        string selector
        string fingerprint
    }
    Metric {
        int id PK
        int page_id FK
        string name
        float value
        string unit
    }
    Screenshot {
        int id PK
        int page_id FK
        string viewport
        string path
    }
    LinkCheck {
        int id PK
        int run_id FK
        string url
        string source_page_url
        int status_code
        string error
        int redirects
    }
    ScrapedItem {
        int id PK
        int run_id FK
        int page_id FK
        string dataset
        string item_key
        json data
        string content_hash
        datetime scraped_at
    }
```

`ScrapedItem.item_key` is the value of the dataset's key field (for example, `upc` or the product URL). The scraper uses
`(dataset, item_key)` to compare runs: new, removed and changed records. `content_hash` makes it quick to find unchanged ones.
A product's price history is a selection of `ScrapedItem` by `item_key` across all runs.

`Issue.fingerprint` = hash(check_name + code + normalised URL + selector), computed by `domain.fingerprint`. Runs are compared by it:
new, fixed and unchanged problems.

## Key technical decisions

### 1. Check interface (plugin architecture)
```python
class Check(Protocol):
    name: str
    needs_driver: bool          # whether a live browser is needed (axe, screenshot)
    def run(self, snapshot: PageSnapshot, driver: WebDriver | None) -> CheckResult: ...
```
`PageSnapshot` and `CheckResult` come from `webpulse.domain`; the protocol itself lives in `checks/base.py`.
A new check can be added without changes to the crawler: create a class and register it in `registry`.

### 2. Waiting for SPA rendering
`time.sleep` is not used anywhere. Instead there is `wait_for_dom_stable(driver, quiet_ms=500, timeout=15)`:
a `MutationObserver` through `execute_async_script` returns a result once the DOM has not changed for `quiet_ms` milliseconds.

### 3. Infinite scroll
Loop: remember the number of elements by selector (or `scrollHeight`) → `window.scrollTo(0, document.body.scrollHeight)`
→ wait for an increase or a timeout → stop after `max_scrolls` or when nothing has changed.

### 4. Console logs
Chrome: `options.set_capability("goog:loggingPrefs", {"browser": "ALL"})` + `driver.get_log("browser")` after loading.
In addition, a `window.onerror` / `unhandledrejection` collector is injected at page start through CDP
`Page.addScriptToEvaluateOnNewDocument`, so that nothing is lost.

### 5. Page HTTP status
Selenium does not expose the status code directly. Options: the performance log (`goog:loggingPrefs: {"performance": "ALL"}`)
with `Network.responseReceived` events, or `PerformanceNavigationTiming.responseStatus` (Chrome 109+). The second option is used, the first is the fallback.

### 6. Parallelism
`ThreadPoolExecutor` + a pool of N drivers (N = number of Grid nodes × max-sessions). The Frontier is thread-safe (`queue.Queue` + a `set` under a lock).
Link checking is separate, through `asyncio` + `httpx.AsyncClient` with a semaphore.

### 7. Local vs Remote
Depending on the config, `BrowserFactory` creates `webdriver.Chrome(...)` (Selenium Manager downloads the driver itself) or
`webdriver.Remote(command_executor=GRID_URL, options=...)`. The rest of the code does not know about this.

### 8. Job and dataset configuration

```yaml
# jobs.yaml
defaults:
  browser: { headless: true, remote_url: null }
  rate_limit_s: 1
  respect_robots: true

datasets:
  books:
    match: "/catalogue/*/index.html"        # which pages to look at
    item_selector: "article.product_page"   # root of one record
    key: upc                                # unique key for diff
    fields:
      title:    { selector: "h1" }
      price:    { selector: "p.price_color", type: price }
      in_stock: { selector: ".availability", type: bool, contains: "In stock" }
      rating:   { selector: "p.star-rating", attr: class, regex: "star-rating (\\w+)",
                  map: { One: 1, Two: 2, Three: 3, Four: 4, Five: 5 }, type: int }
      upc:      { selector: "table tr:nth-child(1) td" }
      image:    { selector: "#product_gallery img", attr: src, type: url }
      url:      { source: page_url }
    required: [title, price, upc]

  quotes:
    match: "/scroll"
    scroll: { enabled: true, item_selector: ".quote", max_scrolls: 20 }
    item_selector: ".quote"
    key: text
    fields:
      text:   { selector: ".text" }
      author: { selector: ".author" }
      tags:   { selector: ".tag", many: true }

  products_auto:
    match: "/product/*"
    from_structured_data: Product            # schema.org JSON-LD, no selectors

jobs:
  books-full:
    preset: full
    start_url: https://books.toscrape.com
    max_pages: 200
    datasets: [books]
    checks: [console, links, performance, seo]
    export: [csv, parquet]

  quotes-scrape:
    preset: scrape
    start_url: https://quotes.toscrape.com/scroll
    max_depth: 0
    datasets: [quotes]

  my-site-audit:
    preset: audit
    start_url: https://staging.example.com
    fail_on: critical

  prices-watch:
    preset: watch
    urls: [https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html]
    datasets: [books]
    schedule: "0 */6 * * *"
    notify:
      telegram: { chat_id_env: TG_CHAT_ID, token_env: TG_TOKEN }
      rules:
        - field_changed: { dataset: books, field: price, min_change_pct: -10 }
        - field_changed: { dataset: books, field: in_stock }

  custom:                                     # no preset: manual stages
    stages: [discover, scrape, snapshot, report]
    start_url: https://quotes.toscrape.com
    datasets: [quotes]
```

CLI:
```bash
webpulse run books-full                          # job from the config
webpulse run --preset scrape --url https://quotes.toscrape.com --dataset quotes
webpulse run --stages discover,audit,scrape --url https://example.com
webpulse run books-full --dry-run                # show the plan: stages, datasets, which URL patterns match what
webpulse audit https://example.com               # shortcut for --preset audit
webpulse scrape https://books.toscrape.com -d books -o books.csv
webpulse discover https://example.com --sitemap-compare
webpulse export --job books-full --dataset books --format parquet
```

Settings priority: CLI > env > job > YAML `defaults` > built-in values, merged as raw mappings before validation
([ADR-0002](../docs/adr/0002-config-owns-jobs-schema.md)).

### 9. Scraper: data extraction
- Works with the **rendered** HTML from `PageSnapshot` (after JS, scrolling and "Load more"), so there are no extra requests.
- Parsing through `selectolax`, without a live driver: fast and easy to test on HTML fixtures.
- If interaction is needed (open a tab, expand a description), the dataset has `actions:` (click / wait / scroll),
  which are executed in the driver before the HTML snapshot.
- Every record is validated by a dynamic pydantic model generated from the field descriptions.
- **Scraper self-monitoring:** if a page fits `match` but no records are found, or
  a field's fill rate drops below the threshold, the issue `scraper_selector_broken` is created. So the scraper itself reports
  that the site changed its markup. Here audit and scraping complement each other.
- For static sites a dataset or job can have `renderer: http`: pages are loaded through httpx without a browser,
  which is 10–50 times faster.

### 10. Docker Compose (target)
```
services:
  selenium-hub      # selenium/hub
  chrome            # selenium/node-chrome, scale: 2
  db                # postgres:16
  migrate           # alembic upgrade head (one-shot)
  prefect-server    # Prefect UI and API, port 4200 (separate schema in Postgres)
  prefect-deploy    # webpulse prefect deploy (one-shot): deployments from jobs.yaml
  prefect-worker    # process work pool, runs WebPulse flows
  dashboard         # streamlit run dashboard/app.py, port 8501
  demo-site         # nginx with the static demo_site
```

### 11. Run orchestration (Prefect)
- Prefect 3 is a **layer on top of** our own pipeline runner (M4.4), not a replacement: the CLI `webpulse run` works without Prefect.
- job = `@flow`, pipeline stage = `@task`. Pages are **not** separate tasks: the crawl stays inside a stage
  with `BrowserPool` (M7.3), so that drivers are reused.
- The schedule comes from the `schedule:` field in `jobs.yaml` (`webpulse prefect deploy` creates the deployments).
- The limit on concurrent browser sessions is the global concurrency limit `selenium-sessions` = number of Grid slots;
  the same job never runs twice at the same time.
- Retries only for idempotent stages (`report`, `notify`, `links`); `Run.orchestrator_run_id` prevents
  a repeated flow run from creating a duplicate run.
- The dashboard starts a job through `run_deployment` and shows a link to the flow run in the Prefect UI.
- Tasks: milestone M12 in `03-tasks.md`. Replaces APScheduler and our own `run_requests` queue (cancelled M7.4 and M6.6).
