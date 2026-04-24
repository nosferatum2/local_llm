from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file="../.env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    WORKER_PORT: int = 8001
    MODEL_URL: str = (
        "https://huggingface.co/bartowski/Qwen2.5-7B-Instruct-GGUF/resolve/main/Qwen2.5-7B-Instruct-Q4_K_M.gguf"
    )
    MODEL_PATH: str = "./worker/models/qwen2.5-7b-instruct-q4_k_m.gguf"
    N_CTX: int = 4096
    N_THREADS: int | None = None
    N_GPU_LAYERS: int = -1
    MAX_TOKENS: int = 2048

    @property
    def model_path_absolute(self) -> Path:
        path = Path(self.MODEL_PATH)
        if path.is_absolute():
            return path
        return (Path(__file__).resolve().parent.parent.parent / path).resolve()


settings = Settings()
