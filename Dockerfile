FROM python:3.12-slim

WORKDIR /app

# Install system deps for asyncpg build
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .

# Step 1: Install CPU-only PyTorch FIRST.
# This prevents pip from pulling multi-GB CUDA packages (nvidia-cublas,
# nvidia-nvshmem, triton, etc.) that sentence-transformers would otherwise
# trigger. --timeout 300 guards against slow connections.
RUN pip install --no-cache-dir --timeout 300 \
    torch \
    --index-url https://download.pytorch.org/whl/cpu

# Step 2: Install the rest of the requirements.
# --extra-index-url is the safety net: if pip somehow re-evaluates torch,
# it will still prefer the CPU wheel over the default CUDA build from PyPI.
RUN pip install --no-cache-dir --timeout 300 \
    -r requirements.txt \
    --extra-index-url https://download.pytorch.org/whl/cpu

# Pre-download the embedding model so it's baked into the image
RUN python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('all-MiniLM-L6-v2')"

COPY . .

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--log-level", "info"]
