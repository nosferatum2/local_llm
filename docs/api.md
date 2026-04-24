# API Documentation

Base URLs
- Gateway: `http://localhost:8000`
- Worker: `http://localhost:8001`

## Gateway Endpoints

### POST /v1/chat/completions

OpenAI-compatible chat completions endpoint. Proxies to the Worker.

**Request body** (`GenerateRequest`):
```json
{
  "model": "qwen2.5-7b-instruct",
  "messages": [
    {"role": "system", "content": "You are a helpful assistant."},
    {"role": "user", "content": "Hello"}
  ],
  "max_tokens": 512,
  "temperature": 0.7,
  "top_p": 1.0,
  "stream": false
}
```

**Response** (`GenerateResponse`):
```json
{
  "id": "chatcmpl-...",
  "object": "chat.completion",
  "created": 1710000000,
  "model": "qwen2.5-7b-instruct",
  "choices": [
    {
      "index": 0,
      "message": {"role": "assistant", "content": "Hello! How can I help?"},
      "finish_reason": "stop"
    }
  ],
  "usage": {
    "prompt_tokens": 10,
    "completion_tokens": 20,
    "total_tokens": 30
  }
}
```

**Streaming**: Set `"stream": true` to receive SSE (`text/event-stream`) chunks of type `chat.completion.chunk`.

### GET /v1/health

Returns combined Gateway + Worker health status.

```json
{
  "status": "ok",
  "gateway": "ok",
  "worker": {
    "status": "ok",
    "model_loaded": true,
    "model_path": "...",
    "error": null
  }
}
```

## Worker Endpoints

### POST /v1/generate

Internal generation endpoint. Accepts the same `GenerateRequest` schema. Returns `GenerateResponse` or SSE stream.

### GET /v1/health

Returns Worker health status (`HealthStatus`).

```json
{
  "status": "ok",
  "model_loaded": true,
  "model_path": "...",
  "error": null
}
```
