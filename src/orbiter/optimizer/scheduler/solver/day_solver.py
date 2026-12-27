from z3 import Int, Bool, Or, And, Implies, Optimize, sat
from typing import Optional, Literal
from dataclasses import dataclass
from common.schemas import Task,ScheduledItem
from datetime import date 


'''All tasks are already prefiltered by the week level solver'''
'''So the tasks of this one is just to set a proper day schedule'''

class day_planner:
    def __init__(self,free_slots:list[tuple[int,int]],
                 min_break_mins:int=5,
                 max_break_mins:int=30, 
                 morning_cutoff_mins:int=780,
                 schedule_date:Optional[date] = None, 
                 )-> dict :
        self.free_slots = free_slots
        self.min_break_mins = min_break_mins
        self.max_break_mins = max_break_mins
        self.morning_cutoff_mins = morning_cutoff_mins
        self.schedule_date = schedule_date or date.today()

    def plan(self, jobs:list[Task],timeout_ms:int = 12000,
                 # If a task or project milestone is inputted then a project milestone 1 cannot be after milestone 2
                 dependencies: Optional[list[tuple[str, str]]] = None, 
                 time_windows: Optional[dict[int, tuple[Optional[int], Optional[int]]]] = None):
        opt = Optimize()
        opt.set("timeout",timeout_ms)
        start_vars = {}
        end_vars = {}
        scheduled_vars = {}
        break_vars={}
        time_windows= time_windows or {}
        for t in jobs:
            start = Int(f"start_{t.task_id}")
            end= Int(f"end_{t.task_id}")
            is_sched = Bool(f"sched_{t.task_id}")
            brk = Int(f"break_{t.task_id}")
            start_vars[t.task_id]=start
            end_vars[t.task_id]=end
            scheduled_vars[t.task_id]=is_sched
            break_vars[t.task_id]=brk
            diff_val= int(t.difficulty)
            opt.add(end==start+ t.est_mins)
            opt.add(And(brk >= self.min_break_mins, brk <= self.max_break_mins))
            fits_in_slot = Or([
                And(start >= slot_s, end <= slot_e)
                for slot_s, slot_e in self.free_slots
            ])
            opt.add(Implies(is_sched, fits_in_slot))
            if t.task_id in time_windows:
                earliest, latest = time_windows[t.task_id]
                if earliest is not None:
                    opt.add(Implies(is_sched, start >= earliest))
                if latest is not None:
                    opt.add(Implies(is_sched, end <= latest))
            weight = t.compute_priority_weight(today=self.schedule_date)
            opt.add_soft(is_sched, weight=weight)

            sleep_fatigue = 5 if t.sleep < 6.5 else 0 
            ideal_break=min(self.max_break_mins, max(self.min_break_mins, int(round(diff_val*2))+sleep_fatigue))
            opt.add_soft(
                Implies(is_sched,brk >= ideal_break),
                weight=max(1,int(diff_val*2))
            )
            if t.est_procrastination_mins >= 25 or t.profile == "Chronic Procrastinator":
                opt.add_soft(
                    And(is_sched, end <= self.morning_cutoff_mins)
                )
        # for i in range(len(jobs)):
        #     for j in range(i + 1, len(jobs)):
        #         t1, t2 = jobs[i], jobs[j]
        #         both = And(scheduled_vars[t1.task_id], scheduled_vars[t2.task_id])
        #         gap_enforced = Or(
        #             end_vars[t1.task_id] + break_vars[t1.task_id] <= start_vars[t2.id],
        #             end_vars[t2.tast_id] + break_vars[t2.task_id] <= start_vars[t1.id],
        #         )
        #         opt.add(Implies(both, gap_enforced))

        # Hard rule: Task dependencies (using task.id)
        # for before_id, after_id in (dependencies or []):
        #     if before_id in scheduled_vars and after_id in scheduled_vars:
        #         both = And(scheduled_vars[before_id], scheduled_vars[after_id])
        #         opt.add(Implies(
        #             both,
        #             end_vars[before_id] + break_vars[before_id] <= start_vars[after_id]
        #         ))
        status = opt.check()
        if status == sat:
            model = opt.model()
        else:
            print(f"Cannot get model, solver status is: {status}") 
        scheduled: list[ScheduledItem] = []
        unscheduled: list[Task] = []
        for t in jobs: 
            if model.evaluate(scheduled_vars[t.task_id]):
                scheduled.append(ScheduledItem(
                    task=t,
                    start_mins=model[start_vars[t.task_id]].as_long(),
                    end_mins=model[end_vars[t.task_id]].as_long(),
                    break_after_mins=model[break_vars[t.task_id]].as_long()
                ))
            else:
                unscheduled.append(t)

        scheduled.sort(key=lambda item: item.start_mins)
        return {"status": "sat", "scheduled": scheduled, "unscheduled": unscheduled}
        
    
