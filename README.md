# Local LLM

An OpenAI-compatible API gateway for running local LLM inference with a Qwen 2.5 7B GGUF model. The system consists of two FastAPI services: a **Gateway** that exposes the public API and a **Worker** that handles model loading and inference via `llama-cpp-python`.

## Quick Start

1. Create `.env` from `.env.example` and adjust as needed.
2. Install dependencies:
   ```bash
   uv sync
   ```
3. Start both services (in separate terminals):
   ```bash
   uv run python -m gateway.main
   uv run python -m worker.main
   ```
4. Call the API:
   ```bash
   curl http://localhost:8000/v1/chat/completions \
     -H "Content-Type: application/json" \
     -d '{"model": "qwen2.5-7b-instruct", "messages": [{"role": "user", "content": "Hello"}]}'
   ```

## Structure

- `gateway/` — Public API gateway, request routing, health polling, CORS
- `worker/` — LLM inference engine, model download, `llama-cpp-python` wrapper
- `shared/` — Pydantic schemas used by both services
- `docs/` — Project documentation
