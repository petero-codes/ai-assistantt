# Scheduled Personal Ops

This tutorial demonstrates how to use OpenJarvis to run **autonomous scheduled agents** that perform recurring personal tasks on a cron-like schedule.

Repository: [petero-codes/ai-assistantt](https://github.com/petero-codes/ai-assistantt)

## Environment variables (`.env`)

Secrets and defaults should **not** be hardcoded. Copy the example file and edit:

```bash
cp .env.example .env
```

| Variable | Used by | Purpose |
|----------|---------|---------|
| `JARVIS_MODEL` | all scripts | LLM id (e.g. `qwen3:8b`) |
| `JARVIS_ENGINE` | all scripts | Backend (e.g. `ollama`) |
| `TAVILY_API_KEY` | optional | If your OpenJarvis `web_search` uses Tavily |
| `DIGEST_TOPICS` | `daily_digest.py` | Default comma-separated topics |
| `CODE_REVIEW_REPO_PATH` | `code_review.py` | Default git repo path |
| `CODE_REVIEW_DAYS` | `code_review.py` | Default review window |
| `GYM_NAME` | `gym_scheduler.py` | Default gym name |
| `SCHEDULER_GYM_CRON` | `gym_scheduler.py --register` | Cron expression |
| `SCHEDULER_GYM_AGENT` | `gym_scheduler.py --register` | Agent name |
| `SCHEDULER_GYM_TOOLS` | `gym_scheduler.py --register` | Comma-separated tools |

Scripts load `.env` automatically via `env_loader.py`. CLI flags override env vars when both are set.

## Install

```bash
pip install -r requirements.txt
# plus your OpenJarvis install (e.g. pip install openjarvis or project-specific)
```

## What This Demonstrates

- Using the `Jarvis` SDK with different agent types (`orchestrator`, `native_react`) and tool sets
- Configuring recurring schedules via TOML and the `jarvis scheduler` CLI
- Integrating with the `TaskScheduler` Python API for programmatic task registration
- Graceful error handling when an inference engine is not available

## Scripts

| Script | Agent | Tools | Schedule | Purpose |
|---|---|---|---|---|
| `daily_digest.py` | `orchestrator` | `web_search`, `think` | Daily 9:00 AM | Search and summarize top news for chosen topics |
| `code_review.py` | `native_react` | `git_log`, `git_diff`, `file_read`, `think` | Monday 8:00 AM | Review the past week of commits in a repository |
| `gym_scheduler.py` | `orchestrator` | `web_search`, `think` | MWF 6:00 AM | Check gym hours and class availability |

## Quick Start

### 1. Run a script manually

```bash
# News digest for AI and robotics
uv run python daily_digest.py --topics "AI,robotics"

# Code review of the current repo (last 7 days)
uv run python code_review.py --repo-path .

# Gym schedule check
uv run python gym_scheduler.py --gym "24 Hour Fitness"
```

All scripts accept `--model` and `--engine` flags (or set `JARVIS_MODEL` / `JARVIS_ENGINE` in `.env`):

```bash
uv run python daily_digest.py \
    --model qwen3:8b --engine ollama --topics "AI,finance"
```

### 2. Set up schedules using the CLI

Register each script as a recurring task with `jarvis scheduler create`:

```bash
# Morning digest every day at 9 AM
jarvis scheduler create "Run daily news digest" \
    --type cron --value "0 9 * * *"

# Weekly code review every Monday at 8 AM
jarvis scheduler create "Run weekly code review" \
    --type cron --value "0 8 * * 1"

# Gym check on MWF at 6 AM
jarvis scheduler create "Check gym schedule" \
    --type cron --value "0 6 * * 1,3,5"
```

Then start the scheduler daemon:

```bash
jarvis scheduler start
```

### 3. Use the TOML configuration

The `schedules.toml` file defines all three schedules in one place:

```toml
[schedules.daily_digest]
type = "cron"
value = "0 9 * * *"
description = "Morning news and social media digest"
script = "daily_digest.py"
```

You can point your own tooling or a custom loader at this file to register tasks in bulk.

### 4. Register via the Python API

The `gym_scheduler.py` script includes a `--register` flag that demonstrates programmatic task registration:

```bash
uv run python gym_scheduler.py --register --gym "Planet Fitness"
```

This uses `TaskScheduler` and `SchedulerStore` directly:

```python
from openjarvis.scheduler import TaskScheduler
from openjarvis.scheduler.store import SchedulerStore

store = SchedulerStore()
scheduler = TaskScheduler(store)
task = scheduler.create_task(
    prompt="Check gym schedule for 'Planet Fitness'",
    schedule_type="cron",
    schedule_value="0 6 * * 1,3,5",
    agent="orchestrator",
    tools="web_search,think",
)
print(f"Task registered: {task.id}, next run: {task.next_run}")
```

## Adding Slack or Channel Output

To send results to a Slack channel (or any other supported channel), pipe the output or extend the scripts:

```bash
# Pipe output to a channel
uv run python daily_digest.py | jarvis channel send slack
```

Use a **webhook URL from environment** (e.g. `SLACK_WEBHOOK_URL` in `.env`) if you extend scripts — do not commit webhooks.

See `jarvis channel list` for all available channels.

## Customization Tips

- **Change topics**: Use `--topics "finance,healthcare,sports"` or set `DIGEST_TOPICS` in `.env`.
- **Review window**: Use `--days 14` with `code_review.py` or `CODE_REVIEW_DAYS` in `.env`.
- **Different agents**: Swap `orchestrator` for `native_react` (or vice versa) in the scripts to compare agent behavior.
- **Add tools**: Extend the `tools` list in any script (e.g., add `"calculator"` or `"file_write"` for saving reports to disk).
- **Model selection**: Use `--model`, `JARVIS_MODEL`, or let OpenJarvis auto-select from what is available.
- **Cron expressions**: Standard five-field cron syntax is supported. Install `croniter` for full expression parsing; without it, basic hour/minute patterns still work.
