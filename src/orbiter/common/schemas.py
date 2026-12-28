from dataclasses import dataclass
from datetime import date
from typing import Literal,Optional
import math
import re
@dataclass
class Profile:
    profile:Literal['Student','Disciplined', 'Chronic Procrastinator',
                     'Busy Worker','Perfectionist'] = "Student"
    id: str 
    name:str
    sleep:float|None=8
    life_event_context: Literal['Normal Routine', 'Holiday/Vacation', 
                        'Exam/Project Crunch'] = "Normal Routine"
    

@dataclass
class Task:
    id: str
    task_id: int
    name: str
    desc: str
    sleep: float
    urg: int
    est_mins: int
    due_date: date
    is_completed:bool
    profile: Literal['Student','Disciplined', 'Chronic Procrastinator',
                     'Busy Worker','Perfectionist'] = "Student"
    
    life_event_context: Literal['Normal Routine', 'Holiday/Vacation', 
                                'Exam/Project Crunch'] = "Normal Routine"
    assignment_scope: Literal["Task", "Project"] = "Task" 
    task_type: Literal['Work', 'Study', 
                       'Reading', 'Meeting', 'Composing'] = "Work"
    difficulty: int | None = None
    act_mins: int = 0.0
    est_procrastination_mins: float = 0.0
    act_procrastination_mins: float = 0.0
    
    '''this is for week planner to check to filter whether these tasks fit the '''

    def compute_priority_weight(self, today: Optional[date] = None) -> int:
        # Fallback to neutral 5.0 if ML difficulty prediction hasn't run yet
        diff_val = float(self.difficulty) if self.difficulty is not None else 5.0

        # 1. Normalize inputs to 0.0 - 1.0
        u = min(max(self.urg / 10.0, 0.0), 1.0)
        d = min(max(diff_val / 10.0, 0.0), 1.0)

        proc_ratio = math.log1p(max(self.est_procrastination_mins, 0.0) / max(self.est_mins, 1))
        p = min(proc_ratio / math.log1p(3.0), 1.0)

        # 2. Base score + core nuance multipliers
        base = (0.50 * u) + (0.20 * d)
        risk_boost = 0.30 * (u ** 1.5) * p
        friction_nudge = 0.15 * d * p * u
        quick_win_bonus = 0.12 if (self.est_mins <= 30 and p < 0.3) else 0.0
        size_penalty = 0.10 * max(0.0, (self.est_mins / 60.0) - 1.0) * (1.0 - u)

        # 3. Context & due-date multipliers from your schema
        today = today or date.today()
        days_left = (self.due_date - today).days
        if days_left <= 0:
            deadline_boost = 0.35   # Due today or overdue
        elif days_left == 1:
            deadline_boost = 0.20   # Due tomorrow
        elif days_left <= 3:
            deadline_boost = 0.10   # Due within 3 days
        else:
            deadline_boost = 0.0

        # Boost Study/Work/Composing during Crunch; damp slightly during Holiday
        context_mult = 1.0
        if self.life_event_context == "Exam/Project Crunch" and self.task_type in ("Study", "Work", "Composing"):
            context_mult = 1.15
        elif self.life_event_context == "Holiday/Vacation" and u < 0.8:
            context_mult = 0.85

        raw_score = (base + risk_boost + friction_nudge + quick_win_bonus + deadline_boost - size_penalty) * context_mult
        return max(1, int(round(raw_score * 100)))


    def __post_init__(self):
        if not re.fullmatch(r"P\d{4}", self.id):
            raise ValueError(f"id must look like P0001, got {self.id!r}")
        words = len(self.desc.split())
        if words < 11:
            raise ValueError(f"desc needs 11+ words, got {words}")
        if not 1 <= self.urg <= 10:
            raise ValueError(f"urg must be 1-10, got {self.urg}")
        if self.difficulty is not None and not 1 <= self.difficulty <= 10:
            raise ValueError(f"difficulty must be 1-10, got {self.difficulty}")

    @property
    def day_of_week(self) -> str:
        # e.g., "Monday", "Friday" — matches training string format
        return self.due_date.strftime("%A")

    @property
    def amount_of_days(self) -> int:
        # Days remaining from today until due_date
        return max(0, (self.due_date - date.today()).days)
@dataclass
class ScheduledItem:
    task: Task
    start_mins: int
    end_mins: int
    break_after_mins: int

    @property
    def time_range(self) -> str:
        return f"{self._fmt(self.start_mins)} - {self._fmt(self.end_mins)}"

    @staticmethod
    def _fmt(mins: int) -> str:
        return f"{mins // 60:02d}:{mins % 60:02d}"


