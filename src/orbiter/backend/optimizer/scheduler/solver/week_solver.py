from z3 import Int, Bool, Or, And, Implies, Optimize, sat,Sum,If
from common.schemas import Task
from dataclasses import dataclass
from typing import Optional, Literal
import pandas as pd

'''based on results from the eda exploration the week level
 planner will return the suggest time slots 
for each day for the day level planner'''

# @dataclass
# class daystats:

class week_planner:
    def __init__(self,sensitivity:int):
        self.cost:int|None=sensitivity
        self.slots={}


    def slots_per_day(self,scores:pd.DataFrame, max_slots=8, cost=15)->dict:
        opt = Optimize()
        slots = {d: Int(d) for d in scores.index}
        for d, n in slots.items():
            total = int(scores.loc[d, "total"])   # Z3 needs a plain int
            opt.add(n >= 0, n <= max_slots)
            opt.maximize(Sum([If(n >= k, total - cost*k, 0)
                            for k in range(1, max_slots + 1)]))
        assert opt.check() == sat
        self.slots = {d: opt.model()[n].as_long() for d, n in slots.items()}
        return 

    def week_schedule(self,slot_mins:int=180, day_start:int=540, day_end:int=1260,
                  breaks:tuple | list[tuple]=(720, 780), gap=30,timeout_ms:int=1500
                  ) -> list[list[str | list[int | list[tuple[int, int]]]]]:
        week = []
        for number, (day, n) in enumerate(self.slots.items(), start=1,):
            opt = Optimize()
            opt.set("timeout",timeout_ms)
            starts = [Int(f"{day}_{i}") for i in range(n)]
            for i, s in enumerate(starts):
                opt.add(s >= day_start, s + slot_mins <= day_end, s % 30 == 0)
                opt.add(Or(s + slot_mins <= breaks[0], s >= breaks[1]))
                if i:
                    opt.add(s >= starts[i - 1] + slot_mins + gap)
            if starts:
                opt.minimize(Sum(starts))   # as early as possible
            if opt.check() != sat:
                raise ValueError(f"{n} slots of {slot_mins} mins do not fit on {day}")
            m = opt.model()
            times = [(m[s].as_long(), m[s].as_long() + slot_mins) for s in starts]
            week.append([day.lower(), [number, times]])
        return week
                

   