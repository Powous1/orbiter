from dataclasses import dataclass
from typing import Callable
from sklearn.base import BaseEstimator
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LinearRegression, RidgeClassifierCV, RidgeCV,LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
import numpy as np 

CAT = ["Profile", "Day_Of_Week", "Life_Event_Context", "Assignment_Scope", "TaskType"]  # CONFIRM
NUM = ["Sleep_Hours", "Difficulty", "Est_Duration_Mins", "Deadline_Urgency","Estimated_Duration_Days"]              # CONFIRM


def _tabular(final: BaseEstimator) -> BaseEstimator:
    cat_pipe = make_pipeline(
        SimpleImputer(strategy="most_frequent"),
        OneHotEncoder(handle_unknown="ignore"),
    )
    num_pipe = make_pipeline(
        SimpleImputer(strategy="median"),
        StandardScaler(),
    )
    pre = ColumnTransformer([
        ("cat", cat_pipe, CAT),
        ("num", num_pipe, NUM),
    ])
    return make_pipeline(pre, final)
@dataclass
class Model:
    features:tuple[str,...]
    filename:str
    target:str
    model:Callable[[],BaseEstimator]

predictors= {
    "procrastination": Model(features=['Profile','Day_Of_Week','Life_Event_Context','TaskType','Sleep_Hours','Difficulty','Energy_Level',
                                        'Fatigue_Level','Mood_Label','Motivation','Est_Duration_Mins','Assignment_Scope','Deadline_Urgency','Estimated_Duration_Days'],filename="procrastination.pkl",
                             target='Predicted_Procrastination_Mins',model=lambda: _tabular(LinearRegression())),
    "difficulty": Model(features=['Description'],filename="difficulty.pkl",
                        target='Difficulty',model=make_pipeline(StandardScaler(),RidgeCV(alphas=np.logspace(-2, 3, 50)))),
    "tasktype": Model(features=['Description'],filename="tasktype.pkl",
                      target="TaskType", model= make_pipeline(StandardScaler(),RidgeClassifierCV(alphas=np.logspace(-2, 3, 50)))),
    "completion": Model(features=['Profile','Day_Of_Week','Life_Event_Context','TaskType','Sleep_Hours','Difficulty',
                                            'Est_Duration_Mins','Assignment_Scope','Deadline_Urgency','Estimated_Duration_Days','Predicted_Procrastination_Mins'],filename="completion.pkl",
                                 target='Is_Completed',model=lambda: _tabular(LogisticRegression(max_iter=1000, class_weight="balanced", random_state=42))),
    "delay": Model(features=['Profile','Day_Of_Week','Life_Event_Context','TaskType','Sleep_Hours','Difficulty','Energy_Level',
                             'Fatigue_Level','Mood_Label','Motivation','Est_Duration_Mins','Assignment_Scope','Deadline_Urgency','Estimated_Duration_Days','Predicted_Procrastination_Mins'],filename="completion.pkl",
                        target='delay',model=lambda: _tabular(LogisticRegression(max_iter=1000, class_weight="balanced", random_state=42))),
         
}

schedulers={}