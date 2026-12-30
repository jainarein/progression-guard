FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/*
WORKDIR /srv
COPY . .
# requirements-model.txt is written by train.py and pins the training versions.
RUN pip install --no-cache-dir "fastapi>=0.110" "uvicorn>=0.29" && \
    if [ -f artifacts/requirements-model.txt ]; then pip install --no-cache-dir -r artifacts/requirements-model.txt; \
    fi
EXPOSE 7860
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-7860}"]
