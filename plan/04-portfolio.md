# 04. Portfolio presentation

## Repository README (M9.1)

Structure:
1. **Name + one line:** "Selenium-powered website auditor and configurable scraper with a history dashboard".
2. **Badges:** CI, coverage, Python version, license.
3. **GIF (10–15 s):** `webpulse audit` in the terminal → the HTML report opens → the dashboard with a chart.
4. **Features:** a short list with emoji markers for the check categories.
5. **Quick start:**
   ```bash
   uvx webpulse audit https://quotes.toscrape.com --max-pages 20
   uvx webpulse scrape https://books.toscrape.com -d books -o books.csv
   # or everything together:
   docker compose up   # dashboard at http://localhost:8501
   ```
6. **Screenshots:** HTML report, dashboard pages Runs / Issues / Compare / Data.
   **Modes:** a table of presets and a short `jobs.yaml` example with a dataset.
7. **Architecture:** the mermaid diagram from `02-architecture.md` + 3–4 sentences about the key decisions.
8. **How to add your own check:** a 15-line class example (shows the plugin architecture).
9. **Benchmarks:** time to crawl 50 pages with 1/2/4 workers.
10. **Roadmap / Limitations:** honest about what is not supported (captchas, sites with anti-bot protection).

## Demo materials (M9.2, M9.3)

- Record the GIF with `vhs` (terminal) and any screen recorder (dashboard).
- Publish a sample HTML report for `demo_site` to GitHub Pages automatically from CI (job `pages`): the README links to it as "📄 Live sample report".
- The dashboard can be deployed to Streamlit Community Cloud with a read-only SQLite database filled with demo runs.

## What the project demonstrates (for a CV / LinkedIn)

- **Selenium beyond "click the button":** `execute_async_script`, CDP, browser logs, Performance API, axe-core injection, mobile emulation, Selenium Grid.
- **Reliability:** no `time.sleep` at all, explicit waits, MutationObserver for SPAs, retry, isolation of check failures.
- **Architecture:** a plugin system for checks, layer separation (browser / crawler / checks / storage / UI), config through pydantic.
- **Data:** SQLAlchemy 2.0 + Alembic, pandas analytics, run comparison through fingerprints.
- **Scraping:** declarative datasets in YAML, typing and validation of records (pydantic), JSON-LD, change tracking and self-monitoring of broken selectors.
- **Configurability:** jobs, stages and presets; one crawl serves both audit and scraping.
- **DevOps:** Docker Compose with Grid and Postgres, CI with a real browser, coverage, pre-commit, mypy strict typing.
- **Testing:** golden tests on our own demo site with known bugs.

CV line:
> **WebPulse** — a Python/Selenium tool for auditing and scraping websites: crawls SPA pages with a real browser, finds broken links, JS errors, performance (Core Web Vitals) and accessibility (axe-core) problems, and collects structured data by declarative YAML rules while tracking its changes. History in PostgreSQL, regressions and data changes in a Streamlit dashboard, notifications in Telegram. Docker Compose + Selenium Grid, CI with integration tests, 80%+ coverage.

## Questions to prepare for in an interview

1. Why Selenium and not Playwright? *(Answer: a deliberate choice for the job/stack, the W3C WebDriver standard, Grid; I know where Playwright would be more convenient: network interception, auto-wait.)*
2. How do you determine that an SPA has "finished loading"?
3. How do you get a page's HTTP status in Selenium?
4. How do you avoid flaky tests?
5. How would you scale the crawl to 10,000 pages? *(Grid, a task queue, separating crawling from link checking, incremental audits.)*
6. How are issues compared between runs if the error text changed slightly? *(a fingerprint without the variable parts.)*
7. Scraping ethics: robots.txt, rate limit, User-Agent.
8. How do you find out that the scraper broke because of a markup change? *(the `scraper_selector_broken` issue, field fill rate.)*
9. Why does a scraper need a browser if httpx is available? *(JS content and scrolling; for static sites there is `renderer: http`.)*
10. How do you keep audit and scraping from opening a page twice? *(one `PageSnapshot` for all consumers.)*

## Pre-publication checklist

- [ ] No secrets in the repository (`.env` in `.gitignore`, login data only from env).
- [ ] `docker compose up` works on a clean machine.
- [ ] The README can be read in 2 minutes, the GIF loads quickly (< 5 MB).
- [ ] All CI badges are green.
- [ ] There is a `v1.0.0` tag and a release with a CHANGELOG.
- [ ] Pin the repository in the GitHub profile.
