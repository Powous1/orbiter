from pathlib import Path
from sentence_transformers import SentenceTransformer

MODEL_ID = "sentence-transformers/static-retrieval-mrl-en-v1"
MODEL_DIR = Path(__file__).resolve().parent /"backend"/ "prediction" / "local_model"

def install():
    if (MODEL_DIR / "modules.json").is_file():
        print(f"Model already installed at {MODEL_DIR}")
        return
    tmp = MODEL_DIR.with_name(MODEL_DIR.name + "_tmp")
    SentenceTransformer(MODEL_ID).save(str(tmp))
    tmp.replace(MODEL_DIR)  # only appears once the save has finished

if __name__ == "__main__":
    install()