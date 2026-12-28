from backend.optimizer.historical.archae import findout,Report,EDAReport
from backend.optimizer.scheduler.optimizer import optimize_week
from backend.optimizer.scheduler.audit import anthony
from common.schemas import Task
from pathlib import Path
import pandas as pd

# test=findout().reportit()
# test.reporting.tables

## this file will have two important class one for sending out the optimized schedules
## another for sending out the eda report for graphing and dashboard

CACHE_DIR=Path("eda_cache")


## allows the code to differentiate whether it wants to use the eda report class for dashboarding/
## for scheduling purposes
class purpose()


def turntodf(self,)
    totals = combined.groupby(level="Day_Of_Week").sum()

by_day = (totals.xs("sum", axis=1, level=1)
          / totals.xs("count", axis=1, level=1))

order = ["Monday", "Tuesday", "Wednesday", "Thursday",
         "Friday", "Saturday", "Sunday"]
by_day = by_day.reindex([d for d in order if d in by_day.index]).round(2)

def score_days(by_day, focus_max=10, sleep_goal=8, delay_cap=120):
    s = pd.DataFrame({
        "completion": 100 * by_day["Is_Completed"],
        "focus": 100 * by_day["Focus_Level"] / focus_max,
        "procrastination": 100 * (1 - by_day["Procrastination_Mins"] / delay_cap),
        "sleep": 100 * by_day["Sleep_Hours"] / sleep_goal,
    }).clip(0, 100)
    s["total"] = (4*s["completion"] + 3*s["focus"]
                  + 2*s["procrastination"] + s["sleep"]) / 10
    return s.round().astype(int)


def translate_eda(report:EDAReport,):
    


class generate_schedule:

class generate_report:

