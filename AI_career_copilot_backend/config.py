import os
from dataclasses import dataclass
from pathlib import Path
from typing import List

from dotenv import load_dotenv


@dataclass
class AppConfig:
    model_name: str = "meta/llama-4-maverick-17b-128e-instruct"
    invoke_url: str = "https://integrate.api.nvidia.com/v1/chat/completions"
    temperature: float = 0.35
    top_p: float = 0.9
    max_tokens: int = 1800
    request_timeout_seconds: int = 60
    max_history_items: int = 20
    retry_attempts: int = 2
    fallback_models: List[str] = None

    @staticmethod
    def load(root_dir: Path) -> "AppConfig":
        load_dotenv(root_dir / ".env")
        fallback_raw = os.getenv("NVIDIA_FALLBACK_MODELS", "meta/llama-3.3-70b-instruct")
        fallback_models = [m.strip() for m in fallback_raw.split(",") if m.strip()]
        return AppConfig(
            model_name=os.getenv("NVIDIA_MODEL", "meta/llama-4-maverick-17b-128e-instruct"),
            invoke_url=os.getenv("NVIDIA_INVOKE_URL", "https://integrate.api.nvidia.com/v1/chat/completions"),
            temperature=float(os.getenv("NVIDIA_TEMPERATURE", "0.35")),
            top_p=float(os.getenv("NVIDIA_TOP_P", "0.9")),
            max_tokens=int(os.getenv("NVIDIA_MAX_TOKENS", "1800")),
            request_timeout_seconds=int(os.getenv("REQUEST_TIMEOUT_SECONDS", "60")),
            max_history_items=int(os.getenv("MAX_HISTORY_ITEMS", "20")),
            retry_attempts=int(os.getenv("NVIDIA_RETRY_ATTEMPTS", "2")),
            fallback_models=fallback_models,
        )


def get_api_key() -> str:
    return (
        os.getenv("NVIDIA_API_KEY")
        or os.getenv("NVAPI_KEY")
        or os.getenv("GEMINI_API_KEY")
        or os.getenv("GOOGLE_API_KEY")
        or ""
    )
