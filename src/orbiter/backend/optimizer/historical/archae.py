import pandas as pd
import numpy as np
import sqlite3
import warnings
from collections.abc import Iterable
from contextlib import closing
from pathlib import Path
from dataclasses import dataclass
from datetime import datetime


# from collections import defaultdict
MAIN_DIR=Path(__file__).resolve()
DATA_DIR=MAIN_DIR.parent.parent.parent/"data"


@dataclass
class comparisons:
    label:str
    actual:str
    est:str

DataSource = str | Path | bytes | pd.DataFrame

SQLITE_EXTS = {".db", ".sqlite", ".sqlite3"}
READERS = {
    ".csv": pd.read_csv,
    ".tsv": lambda p: pd.read_csv(p, sep="\t"),
    ".json": pd.read_json,
    ".jsonl": lambda p: pd.read_json(p, lines=True),
    ".parquet": pd.read_parquet,
    ".feather": pd.read_feather,
    ".xlsx": lambda p: _concat(pd.read_excel(p, sheet_name=None).values()),
}
SUPPORTED = SQLITE_EXTS | READERS.keys()


def _concat(frames):
    frames = list(frames)
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


def _read_tables(conn, table=None):
    """Read one table, or every table stacked together."""
    names = [r[0] for r in conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' "
        "AND name NOT LIKE 'sqlite_%'")]
    if table is not None:
        if table not in names:
            raise ValueError(f"Table not found: {table}")
        names = [table]
    quoted = ('"' + n.replace('"', '""') + '"' for n in names)
    return _concat(pd.read_sql_query(f"SELECT * FROM {q}", conn) for q in quoted)


class DatasetLoader:
    @staticmethod
    def safe(source: DataSource, table: str | None = None) -> pd.DataFrame:
        if isinstance(source, pd.DataFrame):
            return source

        if isinstance(source, bytes):  # in-memory SQLite db (Python 3.11+)
            with closing(sqlite3.connect(":memory:")) as conn:
                conn.deserialize(source)
                return _read_tables(conn, table)

        path = Path(source)
        ext = path.suffix.lower()
        if ext in SQLITE_EXTS:
            uri = path.resolve().as_uri() + "?mode=ro"
            with closing(sqlite3.connect(uri, uri=True)) as conn:
                return _read_tables(conn, table)
        if ext in READERS:
            return READERS[ext](path)
        raise ValueError(f"Unsupported file type: {path.name}")

    @classmethod
    def combine(cls, source: DataSource | Iterable[DataSource],
                table: str | None = None) -> pd.DataFrame:
        single = (str, Path, bytes, pd.DataFrame)
        if isinstance(source, single) or not isinstance(source, Iterable):
            raw_items = [source]
        else:
            raw_items = list(source)

        items = []
        for item in raw_items:
            if isinstance(item, (str, Path)) and Path(item).is_dir():
                items.extend(sorted(
                    p for p in Path(item).iterdir()
                    if p.is_file() and p.suffix.lower() in SUPPORTED))
            else:
                items.append(item)

        if not items:
            raise ValueError("There needs to be at least one instance of a dataset object")

        combined = _concat(cls.safe(s, table) for s in items)
        if "Description" in combined.columns:
            # Keep rows with no Description instead of treating them as duplicates
            col = combined["Description"]
            combined = combined[col.isna() | ~col.duplicated()].reset_index(drop=True)
        return combined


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

    def filterdf(self,months:int,user_id:None|str)->pd.DataFrame:
        if self.df is None:
            self.df = DatasetLoader.combine(DATA_DIR/"bootup_data")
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