import os

# Keep the mirror as the local default, but let the environment (e.g. the Docker image) override it
os.environ.setdefault("HF_ENDPOINT", "https://hf-mirror.com")

from langchain_huggingface import HuggingFaceEmbeddings
from chatbot.config import EMBEDDING_MODEL

try:
    embeddings = HuggingFaceEmbeddings(model_name="./my_local_model")
except Exception:

    embeddings = HuggingFaceEmbeddings(model_name="BAAI/bge-small-en-v1.5")