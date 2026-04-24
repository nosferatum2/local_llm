# Architecture

## Overview

```
┌─────────────┐      ┌─────────────┐      ┌─────────────┐
│   Client    │─────▶│   Gateway   │─────▶│   Worker    │
│  (OpenAI)   │◀─────│   :8000     │◀─────│   :8001     │
└─────────────┘      └─────────────┘      └─────────────┘
```

- **Gateway** (`gateway/`) — FastAPI service that exposes an OpenAI-compatible `/v1/chat/completions` endpoint and proxies requests to the Worker. It also performs periodic health checks on the Worker.
- **Worker** (`worker/`) — FastAPI service that loads a Qwen 2.5 7B GGUF model with `llama-cpp-python`, exposes a `/v1/generate` endpoint, and streams or returns full chat completions.

## Gateway (`gateway/`)

| Module | Responsibility |
|--------|--------------|
| `main.py` | FastAPI application, lifespan, CORS, JSON sanitization middleware |
| `core/config.py` | Pydantic-settings configuration (ports, worker URL, CORS, timeout) |
| `core/logging.py` | Standardized logging setup |
| `services/worker_client.py` | Async HTTPX client for calling the Worker |
| `api/deps.py` | FastAPI dependency for injecting `WorkerClient` |
| `api/v1/endpoints/health.py` | Aggregated health: gateway + worker status |
| `api/v1/endpoints/chat.py` | `/v1/chat/completions` — proxies to worker with SSE streaming support |
| `middleware/json_sanitize.py` | ASGI middleware that re-parses JSON with `strict=False` to tolerate unescaped control characters |

## Worker (`worker/`)

| Module | Responsibility |
|--------|--------------|
| `main.py` | FastAPI application, lifespan loads the LLM engine in a thread executor |
| `core/config.py` | Model URL/path, context size, threads, GPU layers, max tokens |
| `core/logging.py` | Standardized logging setup |
| `services/llm_engine.py` | Model download, Llama loading, sync/async generate, sync/async stream |
| `api/v1/endpoints/health.py` | Worker health: model loaded, path, startup errors |
| `api/v1/endpoints/generate.py` | `/v1/generate` — chat completion endpoint with streaming SSE |

## Shared (`shared/`)

| Module | Responsibility |
|--------|--------------|
| `schemas.py` | Pydantic models: `GenerateRequest`, `GenerateResponse`, `GenerateStreamChunk`, `HealthStatus`, `Message`, `Choice`, `Usage` |

## Data Flow

### Non-streaming request

1. Client `POST /v1/chat/completions` to Gateway.
2. Gateway `POST /v1/generate` to Worker via `WorkerClient`.
3. Worker calls `LLMEngine.generate()` (async wrapper around sync `llama-cpp-python`).
4. Worker returns `GenerateResponse`.
5. Gateway returns JSON to Client.

### Streaming request

1. Client `POST /v1/chat/completions` with `"stream": true`.
2. Gateway opens an HTTPX stream to Worker `/v1/generate`.
3. Worker uses `LLMEngine.generate_stream()` (async iterator over sync generator).
4. Worker yields SSE chunks (`data: {...}\n\n`).
5. Gateway proxies raw chunks as `StreamingResponse` with `text/event-stream`.

## Concurrency Model

- `llama-cpp-python` operates synchronously in a background `ThreadPoolExecutor` (max 1 worker).
- The Worker wraps sync calls with `asyncio.run_in_executor`.
- Streaming uses an `asyncio.Queue` bridged from the sync generator thread.
