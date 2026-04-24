# Deployment

## Prerequisites

- Python >= 3.14
- `uv` for dependency management
- (Optional) CUDA/ROCm for GPU offload via `llama-cpp-python`

## Install

```bash
uv sync
```

This installs FastAPI, Uvicorn, HTTPX, llama-cpp-python, and other dependencies.

## Run Locally

Start the Worker first so the Gateway can reach it during its health poll.

```bash
# Terminal 1 — Worker
uv run python -m worker.main

# Terminal 2 — Gateway
uv run python -m gateway.main
```

## Model Download

On first startup the Worker downloads the GGUF model from `MODEL_URL` into `MODEL_PATH` if it does not already exist. Progress is logged to stdout.

## Docker (Optional)

A `.dockerignore` is included. Example multi-stage Dockerfile:

```dockerfile
FROM ghcr.io/astral-sh/uv:python3.14-bookworm-slim
WORKDIR /app
COPY . .
RUN uv sync
EXPOSE 8000 8001
```

Run each service in its own container and set `WORKER_URL` accordingly.

## Health Checks

- **Gateway**: `GET http://localhost:8000/v1/health`
- **Worker**: `GET http://localhost:8001/v1/health`

## Troubleshooting

| Symptom | Likely Cause | Fix |
|---------|--------------|-----|
| Gateway returns 503 | Worker not running or failed to load model | Check Worker logs and `/v1/health` |
| Slow first request | Model is downloading or loading | Wait for startup logs to show "Model loaded successfully" |
| High CPU usage | No GPU offload | Set `N_GPU_LAYERS=-1` and ensure llama-cpp-python is compiled with GPU support |
