# from prediction.globs.prediction import  Procrastination_model
# from prediction.train.trainer import MegaMind
from functools import lru_cache
from sentence_transformers import SentenceTransformer
from pathlib import Path
BASE_DIR = Path(__file__).resolve().parent
MODEL_CACHE_DIR = (BASE_DIR / "local_model").resolve()
MODEL_NAME = "static-retrieval-mrl-en-v1"

@lru_cache(maxsize=1)
def load_embedder() -> SentenceTransformer:
    if not MODEL_CACHE_DIR.exists():
        raise FileNotFoundError(f"Local model directory not found: {MODEL_CACHE_DIR}")

    return SentenceTransformer(
        MODEL_NAME,
        cache_folder=str(MODEL_CACHE_DIR),
        device="cpu",
        local_files_only=True,
    )
# embedder= load_embedder()
# mmind= MegaMind(embedding_model=embedder)
# pml= Procrastination_model()

#make this return eda values not only predictions for the optimizer section


