import json
import time
from datetime import UTC, datetime
from typing import Dict, List

import requests

from .config import AppConfig, get_api_key
from .prompts import SUPPORTED_MODES, system_prompt, user_prompt
from .types import ModelResponse, UserProfile


class CareerCopilotService:
    def __init__(self, config: AppConfig):
        self.config = config

    def build_context_payload(
        self,
        profile: UserProfile,
        history: List[Dict[str, str]],
        metadata: Dict,
    ) -> str:
        payload = {
            "profile": profile.to_dict(),
            "metadata": metadata,
            "conversation_history": history[-self.config.max_history_items :],
            "generated_at": datetime.now(UTC).isoformat().replace("+00:00", "Z"),
        }
        return json.dumps(payload, ensure_ascii=True, indent=2)

    def _extract_retry_seconds(self, message: str) -> int:
        import re

        match = re.search(r"retry in\s+([0-9]+(?:\.[0-9]+)?)s", message, flags=re.IGNORECASE)
        if not match:
            return 0
        return int(float(match.group(1)))

    def _normalize_exception(self, exc: Exception) -> RuntimeError:
        text = str(exc)
        upper = text.upper()

        if "RESOURCE_EXHAUSTED" in upper or "429" in upper or "QUOTA" in upper:
            wait_seconds = self._extract_retry_seconds(text)
            wait_hint = f" Wait about {wait_seconds} seconds and retry." if wait_seconds > 0 else ""
            return RuntimeError(
                "NVIDIA API quota/rate limit reached (HTTP 429). "
                "Use a key/project with available quota or reduce request frequency."
                f"{wait_hint}"
            )

        if "401" in upper or "403" in upper or "UNAUTHORIZED" in upper:
            return RuntimeError("NVIDIA API key invalid or unauthorized. Set NVIDIA_API_KEY in .env.")

        if "404" in upper or "NOT_FOUND" in upper:
            return RuntimeError(
                "Configured NVIDIA model is unavailable for this account/API endpoint. "
                "Update NVIDIA_MODEL or NVIDIA_FALLBACK_MODELS in .env."
            )

        return RuntimeError(f"Model request failed: {text}")

    def _headers(self) -> Dict[str, str]:
        api_key = get_api_key()
        if not api_key:
            raise RuntimeError("Missing NVIDIA_API_KEY (or NVAPI_KEY) in .env")
        return {
            "Authorization": f"Bearer {api_key}",
            "Accept": "application/json",
            "Content-Type": "application/json",
        }

    def _chat_completion(self, model_name: str, mode: str, context_payload: str, question: str) -> str:
        payload = {
            "model": model_name,
            "messages": [
                {"role": "system", "content": system_prompt(mode)},
                {"role": "user", "content": user_prompt(mode, context_payload, question)},
            ],
            "max_tokens": self.config.max_tokens,
            "temperature": self.config.temperature,
            "top_p": self.config.top_p,
            "stream": False,
        }

        response = requests.post(
            self.config.invoke_url,
            headers=self._headers(),
            json=payload,
            timeout=self.config.request_timeout_seconds,
        )

        try:
            data = response.json()
        except Exception:
            data = {"raw": response.text}

        if response.status_code >= 400:
            raise RuntimeError(f"{response.status_code} {data}")

        choices = data.get("choices") or []
        if not choices:
            raise RuntimeError(f"No choices returned by API: {data}")

        message = choices[0].get("message") or {}
        text = (message.get("content") or "").strip()
        if not text:
            raise RuntimeError("Model returned empty response")
        return text

    def run_mode(self, mode: str, context_payload: str, question: str = "") -> ModelResponse:
        if mode not in SUPPORTED_MODES:
            raise ValueError(f"Unsupported mode: {mode}")

        configured_fallbacks = [m.strip() for m in (self.config.fallback_models or []) if m.strip()]
        models_to_try = [self.config.model_name] + [m for m in configured_fallbacks if m != self.config.model_name]

        latest_exception = None
        start = time.perf_counter()

        for model_name in models_to_try:
            attempt = 0
            while attempt <= self.config.retry_attempts:
                try:
                    text = self._chat_completion(model_name, mode, context_payload, question)
                    latency_ms = int((time.perf_counter() - start) * 1000)
                    return ModelResponse(
                        mode=mode,
                        content=text,
                        model_name=model_name,
                        latency_ms=latency_ms,
                    )
                except Exception as exc:
                    latest_exception = exc
                    attempt += 1
                    if attempt <= self.config.retry_attempts:
                        time.sleep(min(1.5 * attempt, 3))

        raise self._normalize_exception(latest_exception if latest_exception is not None else RuntimeError("Unknown model failure"))
