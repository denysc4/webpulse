# 01. Product overview

## Problem

Small teams and freelancers rarely have site quality monitoring set up. After every deploy, broken links,
JS errors, slow pages or accessibility problems may appear, and nobody notices them.
Existing tools (Lighthouse, Screaming Frog) either check a single page, or are paid,
or work poorly with SPAs and pages behind a login.

## Solution

A CLI and a dashboard. Together they:
1. Crawl the site with a **real browser** (Selenium), so they see what the user sees, including JS content.
2. Run a set of checks on every page and collect metrics.
3. Store the results of every run in a database.
4. Show trends, regressions between runs and details for each page.
5. Can work in CI: `webpulse audit ... --fail-on critical` returns a non-zero exit code.
6. Extract structured data from pages (products, prices, articles, quotes) by rules in YAML,
   export it to CSV / JSON / Parquet and track changes between runs.
7. All of this is configurable: the config describes **jobs**, and each job chooses what to do.

## Operating modes

| Mode (preset) | What it does |
|---|---|
| `audit` | Quality analysis: crawl + checks + link checking + report |
| `scrape` | Data collection: crawl + extraction by datasets + export |
| `full` | Analysis and scraping in **one** crawl (each page is opened once) |
| `discover` | Site map: list of URLs, tree, `sitemap.xml` generation, finding pages missing from the sitemap |
| `monitor` | Quick check of a fixed list of pages without crawling, for cron |
| `snapshot` | Screenshots of all pages in all viewports, gallery and archive |
| `watch` | Watching data (price, availability) with a Telegram / webhook notification |
| custom | Any set of stages: `stages: [discover, scrape, snapshot, report]` |

Running: `webpulse run <job>` from the config, or `webpulse run --preset scrape --url ...`, or the shortcuts
`webpulse audit URL`, `webpulse scrape URL -d books`. The `--dry-run` flag shows the plan without starting a browser.

## Functionality

### Crawling (crawler)
- Start from one URL, breadth-first crawl (BFS) within the domain.
- Limits: `--max-pages`, `--max-depth`, include/exclude URL patterns.
- Respect for `robots.txt` and a delay between requests (rate limit).
- Dynamic content:
  - waiting for the SPA to finish rendering (readyState + no DOM changes for N ms);
  - infinite scroll (scroll while new elements appear, with a limit);
  - pagination through a "Next" / "Load more" button.
- Login through a YAML scenario (fill in fields, click a button, wait for a selector), after which protected pages are crawled.
- Several viewports: desktop (1920×1080), tablet (768×1024), mobile (390×844).

### Checks
| Check | What it finds | How |
|---|---|---|
| `links` | Broken links (4xx/5xx, timeout), redirect chains | Collecting `href` through Selenium → asynchronous HEAD/GET through `httpx` |
| `console` | JS errors and warnings in the console, uncaught exceptions | `goog:loggingPrefs` / `driver.get_log("browser")` |
| `performance` | TTFB, DOMContentLoaded, Load, LCP, CLS, number and size of resources | `performance.getEntriesByType(...)`, `PerformanceObserver` (buffered) |
| `accessibility` | WCAG violations (contrast, alt, label, ARIA) | `axe-core` injection + `execute_async_script` |
| `seo` | title, meta description, number of h1, canonical, `lang`, image alt | DOM queries |
| `screenshot` | Full-page screenshot for each viewport | CDP `Page.captureScreenshot` with `captureBeyondViewport` |

Every finding is an `Issue` with a severity (`critical` / `major` / `minor` / `info`), a message, a CSS selector (if any) and a link to documentation.

### Data scraping
- **Datasets** are described in YAML: which pages to look at (`match`), what counts as one record (`item_selector`),
  which fields to collect (CSS selector, attribute, regex, value mapping) and their types (`str`, `int`, `price`, `bool`, `date`, `url`, lists).
- Works with already rendered HTML, so it sees content loaded by JS, infinite scroll and "Load more".
- The record key (`key`) makes it possible to compare runs: new, removed and changed records, product price history.
- Automatic schema.org extraction (JSON-LD / microdata) without selectors.
- Actions before extraction (click a tab, expand a description).
- **Self-monitoring:** if the site changed its markup and the selectors stopped working, the scraper creates the issue
  `scraper_selector_broken` and can send a notification.
- For static sites — a browserless mode (`renderer: http`), several times faster.
- Export: CSV, JSON, Parquet. Dashboard: a "Data" page with a table, filters, charts and changes.

### Scores
- For each category (links, console, performance, a11y, seo) — a score of 0–100.
- The total score is a weighted average (weights in the config).

### Reports
- Static HTML report (a single file, can be opened without a server).
- JSON export for integrations.
- Summary in the terminal (Rich table).

### Dashboard (Streamlit)
- List of sites and runs.
- Chart of the total score and category scores over time.
- Issues table with filters (category, severity, page) and search.
- Page details: metrics, issues, screenshots per viewport.
- Comparison of two runs: new, fixed and unchanged issues, metric deltas.
- A "Run" button for a job or preset (through Prefect, M12.5).

### Run orchestration (Prefect)
- Regular job runs on a cron schedule from `jobs.yaml`.
- Manual runs from the dashboard or the Prefect UI, run history and logs, retries.
- A limit on concurrent browser sessions based on the number of Selenium Grid slots.

## User stories

1. *As a developer,* I run `webpulse audit https://mysite.com` and in a few minutes get an HTML report with all broken links and JS errors.
2. *As a developer,* I add WebPulse to CI so that the pipeline fails if critical issues appear.
3. *As a site owner,* I open the dashboard and see that after yesterday's deploy the performance score dropped from 85 to 60, and which pages got worse.
4. *As a QA engineer,* I configure login in YAML and check the account area that an anonymous crawler cannot reach.
5. *As a designer,* I review screenshots of all pages in the mobile viewport in one place.
6. *As an analyst,* I describe in YAML which fields to collect from a catalogue, run `webpulse scrape` and get a clean CSV with correct types.
7. *As a shopper or marketer,* I set up `watch` for several products and get a Telegram message when a price drops by 10%+.
8. *As a scraper developer,* I immediately learn that a site changed its markup, because WebPulse reports broken selectors.

## Constraints and ethics

- Demos and tests only on **our own demo site** (included in the repository) and on training sites
  ([quotes.toscrape.com](https://quotes.toscrape.com), [books.toscrape.com](https://books.toscrape.com),
  [the-internet.herokuapp.com](https://the-internet.herokuapp.com)).
- By default: respect for `robots.txt`, a delay ≥ 1 s, an explicit User-Agent `WebPulse/<version>`.
- No bypassing of captchas or anti-bot protection: this is outside the project.

## Scope and order

There is no MVP split: the whole scope is implemented, tasks are done sequentially in the order from
[03-tasks.md](03-tasks.md), section "Execution order". Each milestone is closed through `/milestone`
(tag `m<n>`), and the last one is followed by the `v1.0.0` release.
