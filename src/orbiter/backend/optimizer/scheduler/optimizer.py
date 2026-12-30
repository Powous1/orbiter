"""Bridge between the week-level and day-level solvers.

The week solver decides WHEN there is time to work on each day.
The day solver decides WHICH tasks go into that time.
Tasks that don't fit on one day roll over to the next.
"""
from datetime import date, timedelta
from typing import Optional

import pandas as pd

from common.schemas import Task
from backend.optimizer.scheduler.solver.day_solver import day_planner
from backend.optimizer.scheduler.solver.week_solver import week_planner

WEEKDAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]


def _date_for(day_name: str, week_start: date) -> date:
    """First date on or after week_start that falls on day_name ('Mon', 'monday', ...)."""
    weekday = WEEKDAYS.index(day_name[:3].lower())
    return week_start + timedelta(days=(weekday - week_start.weekday()) % 7)


def _pick_candidates(
    remaining: list[Task],
    slots: list[tuple[int, int]],
    day_date: date,
    dependencies: Optional[list[tuple[int, int]]],
    limit: int,
) -> list[Task]:
    """Highest priority tasks that fit in a slot and aren't blocked by a prerequisite."""
    longest = max(end - start for start, end in slots)
    ranked = sorted(
        (t for t in remaining if t.est_mins <= longest),
        key=lambda t: t.compute_priority_weight(today=day_date),
        reverse=True,
    )
    pending = {t.task_id for t in remaining}
    picked: list[Task] = []
    chosen: set[int] = set()
    for t in ranked:
        if len(picked) == limit:
            break
        # a prerequisite must be finished already or be offered on the same day
        blocked = any(
            after == t.task_id and before in pending and before not in chosen
            for before, after in (dependencies or [])
        )
        if not blocked:
            picked.append(t)
            chosen.add(t.task_id)
    return picked


def optimize_week(
    tasks: list[Task],
    scores: pd.DataFrame,  # index: weekday names, column: "total"
    week_start: Optional[date] = None,
    sensitivity: int = 15,  # cost per extra slot: higher means fewer slots
    max_slots: int = 8,
    dependencies: Optional[list[tuple[int, int]]] = None,  # (before task_id, after task_id)
    time_windows: Optional[dict] = None,  # minutes of day, applied on any day
    week_options: Optional[dict] = None,  # slot_mins, day_start, day_end, lunch, gap
    day_options: Optional[dict] = None,   # min_break_mins, max_break_mins, ...
    timeout_ms: int = 12000,              # per day
    max_candidates: int = 8,              # tasks offered to the day solver at once
) -> dict:
    week_start = week_start or date.today()

    week = week_planner(sensitivity)
    # A high score can ask for more slots than fit in a day, so lower the cap until they fit
    for cap in range(max_slots, -1, -1):
        week.slots_per_day(scores, max_slots=cap, cost=week.cost)
        try:
            free = week.week_schedule(**(week_options or {}))
            break
        except ValueError:
            if cap == 0:
                raise

    # week_schedule returns [[day, [number, [(start, end), ...]]], ...]
    dated = sorted(
        (_date_for(day, week_start), day, slots) for day, (_, slots) in free
    )

    remaining = [t for t in tasks if not t.is_completed]
    days = []
    for day_date, day_name, slots in dated:
        result = {"status": "skipped", "scheduled": [], "unscheduled": remaining}
        if slots and remaining:
            planner = day_planner(slots, schedule_date=day_date, **(day_options or {}))
            picked = _pick_candidates(
                remaining, slots, day_date, dependencies, max_candidates
            )
            result = planner.plan(
                picked,
                timeout_ms=timeout_ms,
                dependencies=dependencies,
                time_windows=time_windows,
            )
        done = {item.task.task_id for item in result["scheduled"]}
        remaining = [t for t in remaining if t.task_id not in done]
        days.append({
            "day": day_name,
            "date": day_date,
            "status": result["status"],
            "free_slots": slots,
            "scheduled": result["scheduled"],
        })

    return {"days": days, "unscheduled": remaining}