FROM pytorch/pytorch:2.12.0-cuda13.0-cudnn9-runtime

WORKDIR /app

# Set environment variables for audio and model directories
ENV AUDIO_DIR=/audio
ENV HF_HOME=/root/.cache/huggingface/hub

# Copy requirements first for caching
COPY requirements.txt .
RUN pip install --no-cache-dir --break-system-packages -r requirements.txt

# Copy the rest into api/ subdirectory to maintain package structure
COPY . api/

# Set working directory to api for imports to work
WORKDIR /app/api

# Add /app to PYTHONPATH so api package can be imported
ENV PYTHONPATH=/app

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
