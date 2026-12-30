from backend.optimizer.historical.archae import findout,Report,EDAReport
from backend.optimizer.scheduler.optimizer import optimize_week
from common.schemas import Task
from pathlib import Path
from typing import Optional
import pandas as pd


# test=findout().reportit()
# test.reporting.tables

## this file will have two important class one for sending out the optimized schedules
## another for sending out the eda report for graphing and dashboard

CACHE_DIR=Path("eda_cache")


## allows the code to differentiate whether it wants to use the eda report class for dashboarding/
## for scheduling purposes

class schedule_week:
    def __init__(self,
            check_history_months: int|None = None,
            user_id:str|None = None,
            threshold:int= 3
    ):  

        if check_history_months <= threshold:
            raise ValueError(f"Choose a month time span longer than {threshold} months")
        self.edareport= findout(months= check_history_months, user_id= user_id).reportit().reporting
    @staticmethod
    def turntodf(combined:pd.DataFrame)->pd.DataFrame:
        if not isinstance(combined,pd.DataFrame):
            raise ValueError("Combined is not ")
        totals = combined.groupby(level="Day_Of_Week").sum()
        by_day = (totals.xs("sum", axis=1, level=1)
                / totals.xs("count", axis=1, level=1))
        order = ["Monday", "Tuesday", "Wednesday", "Thursday",
                "Friday", "Saturday", "Sunday"]
        by_day= by_day.reindex([d for d in order if d in by_day.index]).round(2)
        return by_day
    @staticmethod
    def score_days(by_day:pd.DataFrame, focus_max:int=10, sleep_goal:int=8, delay_cap=120):
        s = pd.DataFrame({
            "completion": 100 * by_day["Is_Completed"],
            "focus": 100 * by_day["Focus_Level"] / focus_max,
            "procrastination": 100 * (1 - by_day["Procrastination_Mins"] / delay_cap),
            "sleep": 100 * by_day["Sleep_Hours"] / sleep_goal,
        }).clip(0, 100)
        s["total"] = (4*s["completion"] + 3*s["focus"]
                    + 2*s["procrastination"] + s["sleep"]) / 10
        return s.round().astype(int)



    '''findout().reportit().reporting is the EDAReport type'''
    def run(self,tasks:list[Task]) ->dict:
        metrics = ["Procrastination_Mins", "Sleep_Hours", "Focus_Level", "Is_Completed"]
        combined = pd.concat(
            {m: self.edareport.tables[("Day_Of_Week", m)] for m in metrics}, axis=1
        )
        by_day= self.turntodf(combined)
        scores= self.score_days(by_day)

        return optimize_week(tasks,scores)

