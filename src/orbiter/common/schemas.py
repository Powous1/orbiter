from dataclasses import dataclass
from datetime import date
from typing import Literal
@dataclass
class Report:
    profile:str
    # optimal:

@dataclass
class Task(kw_only=True):
    profile: Literal['Student','Disciplined', 'Chronic Procrastinator',
                     'Busy Worker','Perfectionist'] = "Student"
    id: int
    name: str
    desc: str
    sleep: float
    urg: int
    est_mins: int
    due_date: date
    life_event_context: Literal['Normal Routine', 'Holiday/Vacation', 
                                'Exam/Project Crunch'] = "Normal Routine"
    assignment_scope: Literal["Task", "Project"] = "Task" 
    task_type: Literal['Work', 'Study', 
                       'Reading', 'Meeting', 'Composing'] = "Work"
    difficulty: float | None = None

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

    


