# Configuration

All settings are loaded from `.env` via `pydantic-settings`.

## Gateway Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `GATEWAY_PORT` | `8000` | Gateway listen port |
| `WORKER_URL` | `http://127.0.0.1:8001` | Worker HTTP base URL |
| `CORS_ORIGINS` | `*` | Comma-separated allowed origins (`*` allows all) |
| `WORKER_TIMEOUT` | `120.0` | HTTP timeout for worker requests (seconds) |
| `WORKER_HEALTH_INTERVAL` | `10.0` | Health poll interval (seconds) |

## Worker Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `WORKER_PORT` | `8001` | Worker listen port |
| `MODEL_URL` | HuggingFace URL | URL to download the GGUF model |
| `MODEL_PATH` | `./worker/models/...` | Local path to store/load the model |
| `N_CTX` | `4096` | Llama context size |
| `N_THREADS` | `os.cpu_count()` | CPU threads for inference |
| `N_GPU_LAYERS` | `-1` | GPU layers to offload (`-1` = all) |
| `MAX_TOKENS` | `2048` | Maximum `max_tokens` allowed per request |

## Example `.env`

```dotenv
GATEWAY_PORT=8000
WORKER_URL=http://127.0.0.1:8001
CORS_ORIGINS=*
WORKER_TIMEOUT=120.0
WORKER_HEALTH_INTERVAL=10.0

WORKER_PORT=8001
MODEL_URL=https://huggingface.co/bartowski/Qwen2.5-7B-Instruct-GGUF/resolve/main/Qwen2.5-7B-Instruct-Q4_K_M.gguf
MODEL_PATH=./worker/models/qwen2.5-7b-instruct-q4_k_m.gguf
N_CTX=4096
N_THREADS=4
N_GPU_LAYERS=-1
MAX_TOKENS=2048
```
