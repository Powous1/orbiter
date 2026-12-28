from sklearn.base import clone,is_classifier
from common.config import Model,predictors
from backend.optimizer.historical.archae import DatasetLoader
from sklearn.metrics import accuracy_score, f1_score, roc_auc_score,mean_squared_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.base import BaseEstimator,clone
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from sentence_transformers import SentenceTransformer
from pathlib import Path
from collections.abc import Iterable
import pickle 
import pandas as pd
import numpy as np


MAIN_DIR = Path(__file__).resolve()
MODEL_DIR = MAIN_DIR.parent.parent / "models"
DATA_DIR = MAIN_DIR.parent.parent.parent / "data"

DataSource = str | Path | pd.DataFrame



class MegaMind:
    def __init__(self,embedding_model,new_user:bool)->None:
        self.embedder:SentenceTransformer= embedding_model
        if new_user is True:
            self.data_dir= DATA_DIR / "bootup_data"
        else:
            self.data_dir= DATA_DIR/ "finished_tasks"
    # @staticmethod
    # def _check(source:DataSource)-> pd.DataFrame:
    #     if isinstance(source,pd.DataFrame):
    #         return source
    #     path = Path(source)
    #     return pd.read_csv(path)

    # @classmethod
    # def combine(cls, source: DataSource | Iterable[DataSource]) -> pd.DataFrame:
    #     if isinstance(source, (str, Path, pd.DataFrame)) or not isinstance(source, Iterable):
    #         raw_items = [source]
    #     else:
    #         raw_items = list(source)

    #     items = []
    #     for item in raw_items:
    #         if isinstance(item, (str, Path)) and Path(item).is_dir():
    #             items.extend(Path(item).glob("*.csv"))
    #         else:
    #             items.append(item)

    #     if not items:
    #         raise ValueError("There needs to be at least one instance of a dataset object")

    #     dfs = [cls._check(s) for s in items]
    #     combined = pd.concat(dfs, ignore_index=True)
    #     if "Description" in combined.columns:
    #         combined = combined.drop_duplicates(subset=["Description"])
    #     return combined

    def _embed(self,df:pd.DataFrame)->pd.DataFrame:
        df =df.copy()
        if df.empty:
            df["Embeddings"] = pd.Series(dtype="object")
            return df
        texts = df["Description"].fillna("").astype(str).tolist()
        embeddings = self.embedder.encode(texts, show_progress_bar=False)
        df["Embeddings"] = list(embeddings)
        return df

    def compare(self,old_model:BaseEstimator | Callable[[], BaseEstimator],X_train, X_test, 
                y_train, y_test):
        new_model = old_model() if callable(old_model) else clone(old_model)
        new_model.fit(X_train,y_train)
        if is_classifier(old_model):
            old_preds = old_model.predict(X_test)
            new_preds = new_model.predict(X_test)

            old_metrics = {
                "accuracy": accuracy_score(y_test, old_preds),
                "f1": f1_score(y_test, old_preds, average="weighted"),
            }
            new_metrics = {
                "accuracy": accuracy_score(y_test, new_preds),
                "f1": f1_score(y_test, new_preds, average="weighted"),
            }
            decision = new_metrics["f1"] > old_metrics["f1"]
        else:
            old_preds = old_model.predict(X_test)
            new_preds = new_model.predict(X_test)

            old_metrics = {
                "mse": mean_squared_error(y_test, old_preds),
                "r2": r2_score(y_test, old_preds),
            }
            new_metrics = {
                "mse": mean_squared_error(y_test, new_preds),
                "r2": r2_score(y_test, new_preds),
            }

            # Decide winner using R2 score (higher is better; lower MSE is better)
            decision = new_metrics["r2"] > old_metrics["r2"]
        if decision:
            print("New Model is better than older Model")
            return new_model
        else: 
            print("Keep the old model")
            return old_model
    def compproc(self, index:str,df:pd.DataFrame):
        get = predictors.get(index)
        if get is None:
            raise KeyError("Model does not exist")
        clean_df = df.dropna(subset=get.target)
        X = clean_df[list(get.features)]
        y = clean_df[get.target]
        X_train, X_test, y_train, y_test = train_test_split(
                    X, y, test_size=0.2, random_state=42
        )
        file_name=get.filename
        direct = Path(MODEL_DIR/file_name)
        
        try:
            old_model = pickle.loads((direct).read_bytes())
            new_model = self.compare(old_model,X_train,X_test,y_train,y_test)
            return new_model,file_name
        except FileNotFoundError:
            new_model= get.model()
            new_model.fit(X_train,y_train)
            y_pred = new_model.predict(X_test)
            new_model: bytes= pickle.dumps(new_model)
            print(f"MSE:{mean_squared_error(y_test,y_pred):.2f} and R2 : {r2_score(y_test,y_pred):.2f}")
            return new_model, file_name


    def search(self,index:str,):
        df = DatasetLoader.combine(self.data_dir)
        if index in ["procrastination","completion"]:
            return self.compproc(index,df)
        else:
            get = predictors.get(index)
            if get is None:
                raise KeyError("Model does not exist")
            df = df.dropna(subset=list(get.features)) 
            _map={ 'Meeting': 0, 'Study': 1, 'Reading': 2, 'Work': 3,'Composing':4 }
            df['TaskType'] = df['TaskType'].map(_map)
            df =self._embed(df)
            file_name= get.filename
            X = np.vstack(df['Embeddings'].values)

            direct= Path(MODEL_DIR/ get.filename)
            y = df[get.target]
            X_train, X_test, y_train, y_test = train_test_split(
                X, y, test_size=0.2, random_state=42
            )
            try: 
                old_model = pickle.loads((direct).read_bytes())
                new_model = self.compare(old_model,X_train, X_test, y_train, y_test)
                return new_model,get.filename
            except FileNotFoundError:
                new_model = clone(get.model)
                new_model.fit(X_train,y_train)
                y_pred = new_model.predict(X_test)
                new_model: bytes= pickle.dumps(new_model)
    
                print(f"MSE:{mean_squared_error(y_test,y_pred):.2f} and R2 : {r2_score(y_test,y_pred):.2f}")
                # metrics = {
                #         "mse": mean_squared_error(y_test, y_pred),
                #         "r2": r2_score(y_test, y_pred),
                #         "accuracy":accuracy_score(y_test, y_pred), 
                #         "f1":f1_score(y_test, y_pred), 
                #         "roc auc":roc_auc_score(y_test, y_pred)
                #     }
                return new_model,file_name


    #use by answer= search() then approve(*answer)
    def approve(self,new_model:bytes,candidate:str):
        safe_name = Path(candidate).name
        FILENAME=MODEL_DIR/safe_name
        FILENAME.parent.mkdir(parents=True, exist_ok=True)
        FILENAME.write_bytes(new_model)
        return 

    


