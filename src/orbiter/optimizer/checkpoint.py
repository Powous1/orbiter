from optimizer.historical.archae import findout,Report
from optimizer.scheduler.optimizer import
from common.schemas import Task

from pathlib import Path
CACHE_DIR=Path("eda_cache")

def generate_schedule(tasks:list[Task],df)
    fo = findout(df=df)
    grep=fo.reportit()
    if isinstance(grep,Report):
        grep
