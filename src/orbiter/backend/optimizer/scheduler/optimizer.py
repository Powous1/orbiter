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


def optimize_week(
    tasks: list[Task],
    scores: pd.DataFrame,  # index: weekday names, column: "total"
    week_start: Optional[date] = None,
    sensitivity: int = 15,  # cost per extra slot: higher means fewer slots
    max_slots: int = 8,
    dependencies: Optional[list[tuple[str, str]]] = None,
    time_windows: Optional[dict] = None,  # minutes of day, applied on any day
    week_options: Optional[dict] = None,  # slot_mins, day_start, day_end, lunch, gap
    day_options: Optional[dict] = None,   # min_break_mins, max_break_mins, ...
    timeout_ms: int = 12000,              # per day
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

    remaining = list(tasks)
    days = []
    for day_date, day_name, slots in dated:
        result = {"status": "skipped", "scheduled": [], "unscheduled": remaining}
        if slots and remaining:
            planner = day_planner(slots, schedule_date=day_date, **(day_options or {}))
            result = planner.plan(
                remaining,
                timeout_ms=timeout_ms,
                dependencies=dependencies,
                time_windows=time_windows,
            )
        remaining = result["unscheduled"]
        days.append({
            "day": day_name,
            "date": day_date,
            "status": result["status"],
            "free_slots": slots,
            "scheduled": result["scheduled"],
        })

    return {"days": days, "unscheduled": remaining}
