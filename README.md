# WebPulse — project plan

**WebPulse** is a Python + Selenium tool that crawls a site (including dynamic SPA pages, infinite scroll and
pages behind a login), checks the quality of every page and/or **extracts data from it** by rules from the config,
stores everything in a database and shows it in a dashboard with history and run comparison.

What exactly to do is set in the configuration: analysis only, scraping only, everything in a single crawl,
or one of the additional modes (`discover`, `monitor`, `snapshot`, `watch`).

The project combines two ideas:
- **#4 Site quality auditor** — broken links, JS errors in the console, performance, accessibility (axe-core), SEO.
- **#5 Dynamic content scraper + dashboard** — collecting data from dynamic pages → pandas → Streamlit,
  all in Docker Compose.

## Plan structure

| File | Contents |
|---|---|
| [plan/01-overview.md](plan/01-overview.md) | Goals, functionality, user stories, constraints, scope |
| [plan/02-architecture.md](plan/02-architecture.md) | Stack, architecture, code structure, data model, key technical decisions |
| [plan/03-tasks.md](plan/03-tasks.md) | Breakdown into milestones and tasks with acceptance criteria, estimates and dependencies |
| [plan/04-portfolio.md](plan/04-portfolio.md) | How to present the project in a portfolio: README, demo, CI badges, what to say in an interview |
| [plan/05-dev-workflow.md](plan/05-dev-workflow.md) | Agent-based development workflow: roles, models, gates, artifacts, Sonnet evaluation, architecture analysis |
| [plan/06-open-questions.md](plan/06-open-questions.md) | Open questions and decisions still to be made |
| [CLAUDE.md](CLAUDE.md) | Project rules for agents: languages, tools, layers, conventions |

## How it is developed

Every task goes through a pipeline of Claude Code agents: spec → spec review → tests → code →
independent verification → code review → documentation. Planning and checks are done by **Opus**, code by **Sonnet**.
Start: `cd ~/my_work/webpulse && claude`, then `/milestone M0 --open`, `/task M0.1`.
Run `/clear` between tasks: all state lives in files, so the next task starts with a clean context.

## Milestones at a glance

| Milestone | Name | Estimate |
|---|---|---|
| M0 | Project skeleton, quality tools, agent infrastructure | ~5.5 h |
| M1 | Browser layer (WebDriver) | ~6 h |
| M2 | Crawler and dynamic content | ~10 h |
| M3 | Checks | ~14 h |
| M4 | Data storage | ~6.5 h |
| M5 | CLI and reports | ~7 h |
| M6 | Dashboard (Streamlit) | ~9 h |
| M7 | Docker, Selenium Grid, parallelism | ~6 h |
| M8 | Tests and CI | ~8 h |
| M9 | Portfolio presentation | ~5 h |
| M10 | Data scraper | ~25.5 h |
| M11 | Run modes: jobs, presets, notifications | ~15 h |
| M12 | Run orchestration (Prefect): schedule, queue, UI | ~10 h |

**Total:** ~127.5 h (sum of the task estimates in `plan/03-tasks.md`). There is no MVP split: tasks are done
sequentially (order: `plan/03-tasks.md`, "Execution order"), and the last milestone is followed by the `v1.0.0` release.

> The estimates are expert judgement: "pure" time of a developer who already knows Python and Selenium. They do not
> include learning new tools or unforeseen problems. A realistic multiplier is ×1.5–2.5
> (see "Where the estimates come from" in `plan/03-tasks.md`).
