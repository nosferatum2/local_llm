import asyncio
import logging
import os
import sys
from collections.abc import AsyncIterator, Iterator
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from typing import Any

import httpx

from worker.core.config import settings

logger = logging.getLogger(__name__)


class LLMEngine:
    def __init__(self) -> None:
        self.model: Any | None = None
        self.executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="llm-inference")

    @staticmethod
    def _log_progress(pct: float) -> None:
        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        sys.stdout.write(f"\r{ts}| INFO     | {logger.name} | Download progress: {pct:.1f}%")
        sys.stdout.flush()

    @staticmethod
    def _finalize_progress() -> None:
        sys.stdout.write("\n")
        sys.stdout.flush()

    def _ensure_model_exists(self) -> None:
        path = settings.model_path_absolute
        if path.exists():
            logger.info("Model already exists at %s", path)
            return

        path.parent.mkdir(parents=True, exist_ok=True)
        logger.info("Downloading model from %s", settings.MODEL_URL)
        with httpx.stream("GET", settings.MODEL_URL, follow_redirects=True) as response:
            response.raise_for_status()
            total = int(response.headers.get("content-length", 0))
            downloaded = 0
            last_logged_pct = -1.0
            with path.open("wb") as f:
                for chunk in response.iter_bytes(chunk_size=8192):
                    f.write(chunk)
                    downloaded += len(chunk)
                    if total:
                        pct = downloaded / total * 100
                        if pct - last_logged_pct >= 1.0:
                            self._log_progress(pct)
                            last_logged_pct = pct
            self._finalize_progress()
        logger.info("Model downloaded to %s", path)

    def load(self) -> None:
        try:
            from llama_cpp import Llama
        except ModuleNotFoundError as exc:
            raise RuntimeError("llama-cpp-python is required to load the worker model") from exc

        self._ensure_model_exists()
        n_threads = settings.N_THREADS or os.cpu_count() or 4
        logger.info(
            "Loading model from %s (n_threads=%d, n_gpu_layers=%d)",
            settings.MODEL_PATH,
            n_threads,
            settings.N_GPU_LAYERS,
        )
        self.model = Llama(
            model_path=str(settings.model_path_absolute),
            n_ctx=settings.N_CTX,
            n_threads=n_threads,
            n_gpu_layers=settings.N_GPU_LAYERS,
            verbose=False,
        )
        logger.info("Model loaded successfully")

    def shutdown(self) -> None:
        self.executor.shutdown(wait=True)
        if self.model:
            del self.model
            self.model = None
        logger.info("LLM engine shut down")

    def generate_sync(
        self,
        messages: list[dict],
        max_tokens: int,
        temperature: float,
        top_p: float,
    ) -> dict:
        if not self.model:
            raise RuntimeError("Model not loaded")
        return self.model.create_chat_completion(
            messages=messages,
            max_tokens=max_tokens,
            temperature=temperature,
            top_p=top_p,
            stream=False,
        )

    def generate_stream_sync(
        self,
        messages: list[dict],
        max_tokens: int,
        temperature: float,
        top_p: float,
    ) -> Iterator[dict]:
        if not self.model:
            raise RuntimeError("Model not loaded")
        return self.model.create_chat_completion(
            messages=messages,
            max_tokens=max_tokens,
            temperature=temperature,
            top_p=top_p,
            stream=True,
        )

    async def generate(
        self,
        messages: list[dict],
        max_tokens: int,
        temperature: float,
        top_p: float,
    ) -> dict:
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(
            self.executor,
            self.generate_sync,
            messages,
            max_tokens,
            temperature,
            top_p,
        )

    async def generate_stream(
        self,
        messages: list[dict],
        max_tokens: int,
        temperature: float,
        top_p: float,
    ) -> AsyncIterator[dict]:
        loop = asyncio.get_running_loop()
        queue: asyncio.Queue[dict | Exception | object] = asyncio.Queue()
        sentinel = object()

        def stream_worker() -> None:
            try:
                for chunk in self.generate_stream_sync(messages, max_tokens, temperature, top_p):
                    loop.call_soon_threadsafe(queue.put_nowait, chunk)
            except Exception as exc:
                loop.call_soon_threadsafe(queue.put_nowait, exc)
            finally:
                loop.call_soon_threadsafe(queue.put_nowait, sentinel)

        future = loop.run_in_executor(self.executor, stream_worker)
        try:
            while True:
                item = await queue.get()
                if item is sentinel:
                    break
                if isinstance(item, Exception):
                    raise item
                yield item
        finally:
            await future
