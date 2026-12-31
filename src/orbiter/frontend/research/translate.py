from backend.prediction.globs.prediction import Procrastination_Model
from backend.prediction.train.trainer import MegaMind
from backend.prediction.checkpoint import load_embedder
from backend.optimizer.checkpoint import schedule_week
from common.schemas import Profile,Task
from dataclasses import asdict
from typing import Optional,Literal
from pathlib import Path
from functools import wraps
from contextlib import closing
import pandas as pd
import sqlite3 

MAIN_DIR=Path(__file__).resolve()
MAIN2_DIR=MAIN_DIR.parent.parent.parent
DATA_DIR= MAIN2_DIR/"backend/data/unfinished_tasks"
embedder=load_embedder()
# class GeneralController:
#     '''class of all functions'''

#     '''turns dbs in unfinished tasks to finished tasks csvs'''
#     @staticmethod
#     def move_dbs_to_finished_dfs(
#         table_name: str,
#         unfinished_dir: Path = DATA_DIR,
#         remove_source_dbs: bool = False,
#     ) -> dict[str, pd.DataFrame]:
#         """
#         Reads all .db files in unfinished_tasks into DataFrames, saves them as CSVs
#         in the sister directory 'finished_tasks', and returns {db_stem: DataFrame}.
#         """
#         finished_dir = unfinished_dir.parent / "finished_tasks"
#         finished_dir.mkdir(parents=True, exist_ok=True)

#         if not unfinished_dir.exists():
#             return {}

#         dataframes: dict[str, pd.DataFrame] = {}

#         for db_path in unfinished_dir.glob("*.db"):
#             with sqlite3.connect(db_path) as conn:
#                 df = pd.read_sql_query(
#                     f"SELECT * FROM {table_name};",
#                     conn,
#                     parse_dates=["due_date"],
#                 )

#             out_path = finished_dir / f"{db_path.stem}.csv"
#             df.to_csv(out_path, index=False)
#             dataframes[db_path.stem] = df

#             if remove_source_dbs:
#                 db_path.unlink()

#         return dataframes

#     '''The user chooses the timeframe (which is set on default as a year ago if no input is given,
#     if the user is new then it will use premade dataset to setup,
#     model_index only has these options )'''
   
    


def _get_db_path( data_dir: Path = DATA_DIR, db_name: str = "tasks_box.db") -> Path:
        """Ensures the directory exists and returns the full database file path."""
        data_dir.mkdir(parents=True, exist_ok=True)
        return data_dir / db_name

class CreateorDeleteTask:
    '''This create useable functions for the ui side to quickly create, delete, and save tasks'''
    def __init__(self,person:Profile,threshold:float,new_user:bool):
        self.profile= person.profile
        self.id = person.id
        self.name= person.name
        self.sleep = person.sleep
        self.pm= Procrastination_Model(embedding_model=embedder)
        self.life_event_context= person.life_event_context
        self.threshold = threshold
        self.retrain=MegaMind(embedding_model=embedder,new_user=new_user)
        @property
        def threshold(self) -> float:
            return self._threshold

        @threshold.setter
        def threshold(self, value: float) -> None:
            if not isinstance(value, float):
                raise TypeError("threshold must be a float.")
            if not (0.0 <= value < 1.0):
                raise ValueError("threshold must be between 0.00 and 0.99.")
            
            # Ensure at most 2 decimal places (e.g., 0.25 passes, 0.255 fails)
            if round(value, 2) != value:
                raise ValueError("threshold must only have up to 2 decimal places (0.xx).")
            
            self._threshold = value
    def suggest(self,desc:str):
        if len(desc.split()) <= 11:
            raise ValueError("Description must be longer than 11 words.")
        vocab={ 0:'Meeting', 1:'Study', 2:'Reading', 3:'Work' }
        tasktype,difficulty=self.pm.suggest(desc)
        tasktype= vocab.get(tasktype.item(), "Work")
        
        return tasktype,difficulty.item()
    # def attach_profile(func):
    #     @wraps(func)
    #     def wrapper(self, task: Task, *args, **kwargs):
    #         task.profile = self.profile
    #         task.id = self.id
    #         task.sleep = self.sleep
    #         task.life_event_context = self.life_event_context
    #         return func(self, task, *args, **kwargs)
    #     return wrapper

    # @attach_profile
    def task_maker(self, task: Task, task_diff: tuple[str, float]):
        task = self.pm.predict_procrastination(task=task, task_diff=task_diff)
        likelihood = self.pm.predict_completion(task)
        return None if likelihood <= self.threshold else task
    

    
    '''Using sqllite to delete tasks based on its task_id'''
    def delete_task(
        self,
        task_id: int,
        data_dir: Path = DATA_DIR,
        db_name: str = "tasks_box.db",
    ) -> bool:
        """Deletes a task by its task_id. Returns True if a row was deleted, False otherwise."""
        db_path = data_dir / db_name
        if not db_path.exists():
            return False

        with sqlite3.connect(db_path) as conn:
            cursor = conn.execute("DELETE FROM tasks WHERE task_id = ?;", (task_id,))
            return cursor.rowcount > 0
    '''
    if the user is new then it will use premade dataset to setup,
    model_index only has these options completion, procrastination, tasktype,difficulty )'''


    def retrain_prediction_model(self,model_index:str, new_user:bool):
        candidate=self.retrain.search(index=model_index)
        self.retrain.approve(*candidate)
        return 

class TheSchedule:
    def __init__(self,user_id:float|None=None
                 ):
        self.user_id=user_id

    def make_schedule(
        self, check_history_months: int, threshold: int, tasks: list[Task]
    ) -> dict:
        """Builds a proposed week. Nothing is saved until it is approved."""
        return schedule_week(
            check_history_months=check_history_months,
            user_id=self.user_id,
            threshold=threshold,
        ).run(tasks)

        
    '''After the schedule is approved, the tasks will be placed into the db'''
    @staticmethod
    def _ensure_completed_column(conn: sqlite3.Connection) -> None:
        """Add is_completed to tables created before the column existed."""
        columns = [r[1] for r in conn.execute("PRAGMA table_info(tasks)")]
        if "is_completed" not in columns:
            conn.execute(
                "ALTER TABLE tasks ADD COLUMN is_completed INTEGER NOT NULL DEFAULT 0"
            )

    def put_in_box(
        self,
        tasks: Optional[Task | list[Task]],
        data_dir: Path = DATA_DIR,
        db_name: str = "tasks_box.db",
    ) -> int:
        """Inserts or updates Task objects. Every task put in is marked not completed."""
        if tasks is None:
            return 0
        task_list = [tasks] if isinstance(tasks, Task) else [t for t in tasks if t is not None]
        if not task_list:
            return 0
        db_path = _get_db_path(data_dir, db_name)

        create_table_sql = """
        CREATE TABLE IF NOT EXISTS tasks (
            task_id INTEGER PRIMARY KEY,
            id TEXT NOT NULL,
            name TEXT NOT NULL,
            "desc" TEXT NOT NULL,
            sleep REAL NOT NULL,
            urg INTEGER NOT NULL,
            est_mins INTEGER NOT NULL,
            due_date TEXT NOT NULL,
            profile TEXT NOT NULL,
            life_event_context TEXT NOT NULL,
            assignment_scope TEXT NOT NULL,
            task_type TEXT NOT NULL,
            difficulty INTEGER,
            est_procrastination_mins REAL NOT NULL,
            act_procrastination_mins REAL NOT NULL,
            is_completed INTEGER NOT NULL DEFAULT 0 CHECK (is_completed IN (0, 1))
        );
        """

        insert_sql = """
        INSERT OR REPLACE INTO tasks (
            task_id, id, name, "desc", sleep, urg, est_mins, due_date,
            profile, life_event_context, assignment_scope, task_type,
            difficulty, est_procrastination_mins, act_procrastination_mins,
            is_completed
        ) VALUES (
            :task_id, :id, :name, :desc, :sleep, :urg, :est_mins, :due_date,
            :profile, :life_event_context, :assignment_scope, :task_type,
            :difficulty, :est_procrastination_mins, :act_procrastination_mins,
            0
        );
        """

        rows = []
        for t in task_list:
            row = asdict(t)
            row["due_date"] = t.due_date.isoformat()  # SQLite stores dates as ISO strings
            rows.append(row)

        with closing(sqlite3.connect(db_path)) as conn, conn:
            conn.execute(create_table_sql)
            self._ensure_completed_column(conn)
            conn.executemany(insert_sql, rows)

        return len(rows)
    def approve(
        self,
        approved_schedule: dict,
        data_dir: Path = DATA_DIR,
        db_name: str = "tasks_box.db",
    ) -> list[Task]:
        """Saves every scheduled task and returns the ones saved."""
        approved = [
            item.task
            for day in approved_schedule["days"]
            for item in day["scheduled"]
        ]
        self.put_in_box(approved, data_dir=data_dir, db_name=db_name)
        return approved
    def mark_completed(
        self,
        task_id: int,
        data_dir: Path = DATA_DIR,
        db_name: str = "tasks_box.db",
    ) -> bool:
        """Sets is_completed to true. Returns False if the task_id doesn't exist."""
        db_path = Path(_get_db_path(data_dir, db_name))
        if not db_path.is_file():
            return False

        with closing(sqlite3.connect(db_path)) as conn, conn:
            if not conn.execute("PRAGMA table_info(tasks)").fetchall():
                return False
            self._ensure_completed_column(conn)
            cur = conn.execute(
                "UPDATE tasks SET is_completed = 1 WHERE task_id = ?", (task_id,)
            )
        return cur.rowcount > 0