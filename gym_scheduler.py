#!/usr/bin/env python3
"""Gym schedule checker — looks up gym hours and class availability.

Configuration: copy ``.env.example`` to ``.env`` (``GYM_NAME``, ``JARVIS_MODEL``, …).

Run manually::

    uv run python gym_scheduler.py --gym "24 Hour Fitness"

Or register as a scheduled task::

    jarvis scheduler create "Gym schedule check" --type cron --value "0 6 * * 1,3,5"

This script also demonstrates using the ``TaskScheduler`` API directly to
register itself as a recurring task.
"""

from __future__ import annotations

import os
from datetime import datetime, timezone

import click

import env_loader  # noqa: F401 — loads `.env` before Click / Jarvis


@click.command()
@click.option(
    "--gym",
    envvar="GYM_NAME",
    default="Local Gym",
    show_default=True,
    help="Gym name to search for. Env: GYM_NAME.",
)
@click.option(
    "--model",
    envvar="JARVIS_MODEL",
    default=None,
    help="Model to use (e.g. qwen3:8b). Env: JARVIS_MODEL.",
)
@click.option(
    "--engine",
    "engine_key",
    envvar="JARVIS_ENGINE",
    default=None,
    help="Engine backend (e.g. ollama). Env: JARVIS_ENGINE.",
)
@click.option(
    "--register/--no-register",
    default=False,
    show_default=True,
    help="Register this script as a recurring task via the scheduler API.",
)
def main(
    gym: str,
    model: str | None,
    engine_key: str | None,
    register: bool,
) -> None:
    """Check gym schedules and class availability."""
    if register:
        _register_task(gym)
        return

    today = datetime.now(timezone.utc).strftime("%A, %Y-%m-%d")
    prompt = (
        f"Today is {today}. Search for the current schedule and class "
        f"availability at '{gym}'. Include:\n"
        "- Opening and closing hours for today\n"
        "- Available group fitness classes (time, name, instructor if listed)\n"
        "- Any closures, maintenance, or special events\n"
        "- A brief recommendation for the best workout window today"
    )

    try:
        from openjarvis import Jarvis

        kwargs: dict[str, str | None] = {}
        if model:
            kwargs["model"] = model
        if engine_key:
            kwargs["engine_key"] = engine_key

        j = Jarvis(**kwargs)  # type: ignore[arg-type]
    except Exception as exc:
        click.echo(
            f"Error: Could not initialize Jarvis: {exc}\n\n"
            "Make sure an inference engine is running (e.g. `ollama serve`) "
            "and the openjarvis package is installed (`uv sync`).",
            err=True,
        )
        raise SystemExit(1) from exc

    try:
        response = j.ask(
            prompt,
            agent="orchestrator",
            tools=["web_search", "think"],
        )
    except Exception as exc:
        click.echo(f"Error during generation: {exc}", err=True)
        raise SystemExit(1) from exc
    finally:
        j.close()

    click.echo(f"\n{'=' * 60}")
    click.echo(f"  Gym Schedule — {today}")
    click.echo(f"  Gym: {gym}")
    click.echo(f"{'=' * 60}\n")
    click.echo(response)
    click.echo(f"\n{'=' * 60}")


def _register_task(gym: str) -> None:
    """Register this script as a recurring scheduled task."""
    cron = os.environ.get("SCHEDULER_GYM_CRON", "0 6 * * 1,3,5")
    agent = os.environ.get("SCHEDULER_GYM_AGENT", "orchestrator")
    tools = os.environ.get("SCHEDULER_GYM_TOOLS", "web_search,think")

    try:
        from openjarvis.scheduler import TaskScheduler
        from openjarvis.scheduler.store import SchedulerStore

        store = SchedulerStore()
        scheduler = TaskScheduler(store)
        task = scheduler.create_task(
            prompt=f"Check gym schedule for '{gym}'",
            schedule_type="cron",
            schedule_value=cron,
            agent=agent,
            tools=tools,
        )
        click.echo(f"Registered scheduled task: {task.id}")
        click.echo(f"  Schedule (cron): {cron}")
        click.echo(f"  Next run: {task.next_run}")
        click.echo(
            "\nStart the scheduler daemon to execute tasks automatically:\n"
            "  jarvis scheduler start"
        )
    except Exception as exc:
        click.echo(f"Error registering task: {exc}", err=True)
        raise SystemExit(1) from exc


if __name__ == "__main__":
    main()
