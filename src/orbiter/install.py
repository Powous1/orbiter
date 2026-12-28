'''run python install.py to install the embedding model need for the prediciton models,
if you want to use MiniLM you have to change which embedding model the code is using yourself
at prediction/checkpoint.py at line 8'''

from sentence_transformers import SentenceTransformer

# model = SentenceTransformer(
#     "all-MiniLM-L6-v2",
# )
model = SentenceTransformer(
    "static-retrieval-mrl-en-v1",
)
model.save("prediction/local_model")