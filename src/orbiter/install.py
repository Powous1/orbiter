from sentence_transformers import SentenceTransformer

# model = SentenceTransformer(
#     "all-MiniLM-L6-v2", trust_remote_code=True
# )
model = SentenceTransformer(
    "static-retrieval-mrl-en-v1",
)
model.save("prediction/local_model")