from common.schemas import Task
from common.config import predictors
from typing import TYPE_CHECKING
import pandas as pd
from pathlib import Path
from backend.prediction.checkpoint import load_embedder
if TYPE_CHECKING:
    from sentence_transformers import SentenceTransformer
import pickle

MAIN_DIR= Path(__file__).resolve()
MODEL_DIR= MAIN_DIR.parent.parent / "models"


class Procrastination_Model:
    def __init__(self,embedding_model:SentenceTransformer):
        self.embed=embedding_model
        self.tasktype_model = self._load("tasktype")
        self.difficulty_model = self._load("difficulty")
        self.procrastination_model = self._load("procrastination")
        self.completion_model = self._load("completion")
    def _load(self, index: str):
        spec = predictors.get(index)
        if spec is None:
            raise KeyError(f"Unknown predictor: '{index}'")
        return pickle.loads((MODEL_DIR / spec.filename).read_bytes())
    def suggest(self,description:str)->tuple[str, float]:
        if description is None:
            raise ValueError("No description to embed")
        clean_text = (description or "").strip()
        embs= self.embed.encode([clean_text],show_progress_bar=False)
        task_type = self.tasktype_model.predict(embs)
        difficulty = self.difficulty_model.predict(embs)
        return [task_type,difficulty]
    def predict_procrastination(
        self, task: Task, task_diff: tuple[str, float]
    ) -> Task:
        task_type, difficulty = task_diff
        spec = predictors["procrastination"]

        row = {
            "Profile": task.profile,
            "Day_Of_Week": task.day_of_week,
            "Life_Event_Context": task.life_event_context,
            "TaskType": task_type,
            "Sleep_Hours": task.sleep,
            "Difficulty": difficulty,
            "Est_Duration_Mins": task.est_mins,
            "Assignment_Scope": task.assignment_scope,
            "Deadline_Urgency": task.urg,
            'Estimated_Duration_Days': task.amount_of_days,
            'Energy_Level':5.173	,
            'Fatigue_Level':3.531,
            'Mood_Label':'Neutral',
            'Motivation': 2.570
            
        }
        self.difficulty= difficulty
        self.task_type=task_type

        # Slice by spec.features to guarantee exact column alignment
        X_input = pd.DataFrame([row])[list(spec.features)]

        pred_mins = float(self.procrastination_model.predict(X_input)[0])
        task.est_procrastination_mins = pred_mins
        return task
    def predict_completion(
            self, task: Task
        ) -> float:

            spec = predictors["completion"]
    
            row = {
                "Profile": task.profile,
                "Day_Of_Week": task.day_of_week,
                "Life_Event_Context": task.life_event_context,
                "TaskType": task.task_type,
                "Sleep_Hours": task.sleep,
                "Difficulty": task.difficulty,
                "Est_Duration_Mins": task.est_mins,
                "Assignment_Scope": task.assignment_scope,
                "Deadline_Urgency": task.urg,
                'Estimated_Duration_Days': task.amount_of_days,
                "Predicted_Procrastination_Mins": task.est_procrastination_mins,
                'Energy_Level':5.173	,
                'Fatigue_Level':3.531,
                'Mood_Label':'Neutral',
                'Motivation': 2.570
            }
    
            # Slice by spec.features to guarantee exact column alignment
            X_input = pd.DataFrame([row])[list(spec.features)]
    
            likelihood = float(self.completion_model.predict(X_input)[0])
            return likelihood

    
