import pandas as pd
import numpy as np
from collections.abc import Iterable
from pathlib import Path
from dataclasses import dataclass
from datetime import datetime
import warnings

# from collections import defaultdict
MAIN_DIR=Path(__file__).resolve()
DATA_DIR=MAIN_DIR.parent.parent.parent/"data"


@dataclass
class comparisons:
    label:str
    actual:str
    est:str

DataSource = str | Path | pd.DataFrame


def last_n_months(df, months, date_col="Date", now=None):
    if date_col not in df.columns:
        raise KeyError(f"Column '{date_col}' not found")
    if not isinstance(months, int) or months <= 0:
        raise ValueError("months must be a positive whole number")
    dates = pd.to_datetime(df[date_col], format="%Y-%m-%d", errors="coerce")

    bad = int(dates.isna().sum())
    if bad:
        warnings.warn(f"{bad} rows have missing or invalid dates and were excluded")

    today = (pd.Timestamp.now() if now is None else pd.Timestamp(now)).normalize()
    cutoff = today - pd.DateOffset(months=months)
    result = df[dates.between(cutoff, today)].copy()
    result[date_col] = dates[result.index]
    return result

class EDAReport:
    '''metrics and groups probably need to be removed from being hardcoded to allow flexibility'''
    METRICS = ["Procrastination_Mins", "Sleep_Hours","Focus_Level", "Is_Completed"]
    GROUPS = ["Profile","Month","Day_Of_Week", "Fatigue_Level", "Energy_Level", "Difficulty"]
    def __init__(self,df:pd.DataFrame,min_rows=34):
        if not isinstance(df,pd.DataFrame):
            raise TypeError("No data frame was passed")
        data= df.copy()
        # if ["Unnamed: 0", "index"] in data.columns:
        #     data = data.drop(columns=['Unnamed: 0', 'index'], errors="ignore").copy()
        if "Is_Completed" in data.columns:
            data["Is_Completed"] = data["Is_Completed"].astype(str).str.lower().map(
                    {"true": 1, "1": 1, "1.0": 1, "yes": 1,
                        "false": 0, "0": 0, "0.0": 0, "no": 0})
        self.df=data
        self.min_rows = min_rows
        self.tables = {}
        self.skipped = {}
    def classeda(self, target: str, base1: str,
                base2: str = "TaskType", min_rows: int = 34) -> pd.DataFrame:
        if self.df is None:
            raise ValueError("No dataframe to conduct classic eda")
        if len(self.df) < min_rows:
            raise ValueError("insufficient rows to conduct proper eda")
        
        df = self.df.copy()
        if base1 ==  "Month":
            df['Date'] = pd.to_datetime(df['Date'])
            df['Month'] = df['Date'].dt.month_name()
            df[target] = pd.to_numeric(df[target], errors="coerce")
            return df.groupby("Month")[target].agg(["sum", "mean"])

        else:
            df[target] = pd.to_numeric(df[target], errors="coerce")
            return df.groupby([base1, base2])[target].agg(["sum", "count"])

    def report(self):
        for group in self.GROUPS:
            for metric in self.METRICS:
                try:
                    self.tables[(group,metric)]=self.classeda(
                        target=metric, base1=group,min_rows=self.min_rows
                    )
                except(KeyError,ValueError) as e:
                    self.skipped[(group, metric)] = str(e)
        return self
    
@dataclass
class Report:
    reporting:EDAReport
    min_delay:float
    day_delay:float
class findout:
    COMPARE={"mins": comparisons(label="Min_Ratio",actual='Actual_Duration_Mins', est='Est_Duration_Mins'),
             "days": comparisons(label="Day_Ratio",actual='Actual_Duration_Days',
                                est='Estimated_Duration_Days')}
    def __init__(self,
                 df:None|pd.DataFrame=None,
                 months:int =12 ,
                 current_time: datetime | None = None,
                 user_id:str|None= None):
        if df is not None and user_id is not None:
            df =df[df['Participant_ID']==user_id]
        self.df=df
        self.user_id=None
        self.months=months
        self.now= current_time
        self.ratio=[]
    @staticmethod
    def safe(source:DataSource)-> pd.DataFrame:
            if isinstance(source,pd.DataFrame):
                return source
            path = Path(source)
            return pd.read_csv(path)
    @classmethod
    def combine(cls, source: DataSource | Iterable[DataSource]) -> pd.DataFrame:
        if isinstance(source, (str, Path, pd.DataFrame)) or not isinstance(source, Iterable):
            raw_items = [source]
        else:
            raw_items = list(source)

        items = []
        for item in raw_items:
            if isinstance(item, (str, Path)) and Path(item).is_dir():
                items.extend(Path(item).glob("*.csv"))
            else:
                items.append(item)

        if not items:
            raise ValueError("There needs to be at least one instance of a dataset object")

        dfs = [cls.safe(s) for s in items]
        combined = pd.concat(dfs, ignore_index=True)
        if "Description" in combined.columns:
            combined = combined.drop_duplicates(subset=["Description"])
        return combined

    def filterdf(self,months:int,user_id:None|str)->pd.DataFrame:
        if self.df is None:
            self.df = self.combine(DATA_DIR)
        # if df is None:
        #     raise ValueError("Insufficient Amount of data to parse")
        df = last_n_months(df=self.df,months=months,now=self.now)
        if user_id:
            return df[df['Participant_ID']==user_id]
        else:
         return df 
    
    @staticmethod
    def ratioed(df:pd.DataFrame,actual:str,est:str,min_rows=5,default_ratio=1.2)->float:
        data = df[[actual,est]].apply(pd.to_numeric,errors="coerce")
        data = data.replace([np.inf,-np.inf],np.nan).dropna()
        data = data[(data[actual] > 0) & (data[est] > 0)]  
        if len(data)< min_rows:
            return default_ratio
        else:
            return float(data[actual].sum()/data[est].sum())
    def grabratios(self, df: pd.DataFrame) -> dict:
        if df is None or df.empty:
            self.ratio = {}
            return self.ratio
        results = {}
        for key, target in self.COMPARE.items():
            if target is None:
                continue

            # Ensure required columns exist before calling ratioed()
            missing = {target.actual, target.est} - set(df.columns)
            if missing:
                raise KeyError(f"Missing columns for '{key}': {missing}")
            results[target.label] = self.ratioed(
                df=df,
                actual=target.actual,
                est=target.est,
            )

        self.ratio = results  # Atomic update: only overwrites once the full loop succeeds
        return self.ratio
        
    def reportit(self)->Report:
        df = self.filterdf(self.months,self.user_id,)
        report=EDAReport(df).report()
        delay_ratios=self.grabratios(df)
        return Report(reporting=report,min_delay=delay_ratios['Min_Ratio'],
                      day_delay=delay_ratios['Day_Ratio'])