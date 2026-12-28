from backend.prediction.globs.prediction import Procrastination_Model
from backend.prediction.train.trainer import MegaMind
from common.schemas import Profile,Task
from dataclasses import asdict
from typing import Optional,Literal
from pathlib import Path
from functools import wraps
import pandas as pd
import sqlite3 

MAIN_DIR=Path(__file__).resolve()
MAIN2_DIR=MAIN_DIR.parent.parent.parent
DATA__DIR= MAIN2_DIR/"backend/data/unfinished_tasks"

class Controller:
    '''class of all functions'''

    @staticmethod
    def move_dbs_to_finished_dfs(
        table_name: str,
        unfinished_dir: Path = DATA__DIR,
        remove_source_dbs: bool = False,
    ) -> dict[str, pd.DataFrame]:
        """
        Reads all .db files in unfinished_tasks into DataFrames, saves them as CSVs
        in the sister directory 'finished_tasks', and returns {db_stem: DataFrame}.
        """
        finished_dir = unfinished_dir.parent / "finished_tasks"
        finished_dir.mkdir(parents=True, exist_ok=True)

        if not unfinished_dir.exists():
            return {}

        dataframes: dict[str, pd.DataFrame] = {}

        for db_path in unfinished_dir.glob("*.db"):
            with sqlite3.connect(db_path) as conn:
                df = pd.read_sql_query(
                    f"SELECT * FROM {table_name};",
                    conn,
                    parse_dates=["due_date"],
                )

            out_path = finished_dir / f"{db_path.stem}.csv"
            df.to_csv(out_path, index=False)
            dataframes[db_path.stem] = df

            if remove_source_dbs:
                db_path.unlink()

        return dataframes
    @staticmethod
    def 

def _get_db_path( data_dir: Path = DATA__DIR, db_name: str = "tasks_box.db") -> Path:
        """Ensures the directory exists and returns the full database file path."""
        data_dir.mkdir(parents=True, exist_ok=True)
        return data_dir / db_name

class CreateTask:
    '''This create useable functions for the ui side to quickly create, delete, and save tasks'''
    def __init__(self,person:Profile,threshold:float):
        self.profile= person.profile
        self.id = person.id
        self.name= person.name
        self.sleep = person.sleep
        self.pm= Procrastination_Model()
        self.life_event_context= person.life_event_context
        self.threshold = threshold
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
        
        return self.pm.suggest(desc)
    def attach_profile(func):
        @wraps(func)
        def wrapper(self, task: Task, *args, **kwargs):
            task.profile = self.profile
            task.id = self.id
            task.sleep = self.sleep
            task.life_event_context = self.life_event_context
            return func(self, task, *args, **kwargs)
        return wrapper

    @attach_profile
    def task_maker(self, task: Task, task_diff: tuple[str, float]):
        task = self.pm.predict(task=task, task_diff=task_diff)
        likelihood = self.pm.predict_completion(task)
        return None if likelihood >= self.threshold else task
    

    
    '''Using sqllite to delete tasks based on its task_id'''
    def delete_task(
        self,
        task_id: int,
        data_dir: Path = DATA__DIR,
        db_name: str = "tasks_box.db",
    ) -> bool:
        """Deletes a task by its task_id. Returns True if a row was deleted, False otherwise."""
        db_path = data_dir / db_name
        if not db_path.exists():
            return False

        with sqlite3.connect(db_path) as conn:
            cursor = conn.execute("DELETE FROM tasks WHERE task_id = ?;", (task_id,))
            return cursor.rowcount > 0




class optimize_schedule:
    def __init__():

    '''this helps format/audit information coming from the users'''
    def format()

    '''This helps the user set the time of when he wants the breaks in each day'''
    def set_breaks()
    '''Inputs all informaiton into the optimizer'''
    def make_schedule(
            
    )
    '''After the schedule is approved, the tasks will be placed into the db'''
    def put_in_box(
            self, 
            tasks: Optional[Task | list[Task]],
            data_dir: Path = DATA_DIR, 
            db_name: str = "tasks_box.db"
        ) -> int:
            """Inserts or updates one or more Task objects into a SQLite database."""
            if tasks is None:
                return 0
            db_path = _get_db_path(data_dir, db_name)
            
            task_list = [tasks] if isinstance(tasks, Task) else [t for t in tasks if t is not None]
            if not task_list:
                return 0
    
            create_table_sql = """
            CREATE TABLE IF NOT EXISTS tasks (
                task_id INTEGER PRIMARY KEY,
                id TEXT NOT NULL,
                name TEXT NOT NULL,
                desc TEXT NOT NULL,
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
                act_procrastination_mins REAL NOT NULL
            );
            """
    
            insert_sql = """
            INSERT OR REPLACE INTO tasks (
                task_id, id, name, desc, sleep, urg, est_mins, due_date,
                profile, life_event_context, assignment_scope, task_type,
                difficulty, est_procrastination_mins, act_procrastination_mins
            ) VALUES (
                :task_id, :id, :name, :desc, :sleep, :urg, :est_mins, :due_date,
                :profile, :life_event_context, :assignment_scope, :task_type,
                :difficulty, :est_procrastination_mins, :act_procrastination_mins
            );
            """
    
            rows = []
            for t in task_list:
                row = asdict(t)
                row["due_date"] = t.due_date.isoformat()  # SQLite stores dates as ISO strings
                rows.append(row)
    
            with sqlite3.connect(db_path) as conn:
                conn.execute(create_table_sql)
                conn.executemany(insert_sql, rows)
    
            return len(rows)
    '''this will approve the schedule and then send the tasks from it to its own db'''
    def approve(
            
    )

    '''please add a function that turns tasks labelled as finished into '''