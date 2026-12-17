
import os
from dotenv import load_dotenv

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")

# llama-3.3-70b-versatile was retired by Groq on 2026-08-16; Groq lists openai/gpt-oss-120b as its replacement.
# Override with the GROQ_MODEL env var if needed.
MODEL_NAME = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")

TYPESENSE_CONFIG = {
    "host": os.getenv("TYPESENSE_HOST"),
    "port": os.getenv("TYPESENSE_PORT", "443"),
    "protocol": os.getenv("TYPESENSE_PROTOCOL", "https"),
    "api_key": os.getenv("TYPESENSE_API_KEY"),
    "collection_name": os.getenv("TYPESENSE_COLLECTION", "nexusrag_documents"),
}
EMBEDDING_MODEL = "BAAI/bge-small-en-v1.5"

TOP_K = 10
CHUNK_SIZE = 1000
CHUNK_OVERLAP = 300
TEMPERATURE = 0
DOCUMENT_PATH = "data/documents/test.txt"
