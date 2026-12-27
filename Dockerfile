# Use an official lightweight Python image
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    HF_ENDPOINT=https://huggingface.co \
    HF_HOME=/app/.cache/huggingface

# Render's small plans allow a fraction of one CPU, but PyTorch starts a thread per host core.
# They use up the allowance waiting on each other, which makes each document search take many seconds.
ENV OMP_NUM_THREADS=1 \
    MKL_NUM_THREADS=1

# Set working directory inside the container
WORKDIR /app

# Install CPU-only PyTorch first so sentence-transformers does not pull the
# multi-GB CUDA build (Render has no GPU and limited memory/disk)
RUN pip install torch --index-url https://download.pytorch.org/whl/cpu

# Copy requirements file first to leverage Docker caching
COPY requirements.txt .
RUN pip install -r requirements.txt

# Download the embedding model at build time so the app does not fetch it on every cold start
RUN python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('BAAI/bge-small-en-v1.5')"

# Copy the rest of the application code into the container
COPY . .

# Render injects $PORT (10000 by default); fall back to 8501 locally
ENV PORT=8501
EXPOSE 8501

HEALTHCHECK CMD python -c "import os, urllib.request; urllib.request.urlopen(f'http://localhost:{os.environ.get(\"PORT\", \"8501\")}/_stcore/health')" || exit 1

# Shell form via sh -c so ${PORT} is expanded at runtime
CMD ["sh", "-c", "streamlit run app_streamlit.py --server.port=${PORT} --server.address=0.0.0.0 --server.headless=true"]
