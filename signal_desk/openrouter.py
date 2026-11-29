"""OpenRouter chat completions. Temperature is fixed at 0."""

from __future__ import annotations

import json
import os
import re
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

_URL = "https://openrouter.ai/api/v1/chat/completions"
_TIMEOUT = 90


class OpenRouterError(RuntimeError):
    pass


def parse_json_object(text: str) -> dict:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", cleaned, flags=re.DOTALL).strip()
    try:
        value = json.loads(cleaned)
    except json.JSONDecodeError:
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start < 0 or end <= start:
            raise
        value = json.loads(cleaned[start : end + 1])
    if not isinstance(value, dict):
        raise json.JSONDecodeError("object required", cleaned, 0)
    return value


def _content(message: dict) -> str:
    content = message.get("content", "")
    if isinstance(content, list):
        parts = []
        for part in content:
            if isinstance(part, dict):
                parts.append(str(part.get("text", "")))
            else:
                parts.append(str(part))
        return "".join(parts)
    return str(content)


def complete(model: str, messages: list[dict]) -> str:
    key = os.environ.get("OPENROUTER_API_KEY", "").strip()
    if not key:
        raise OpenRouterError("OPENROUTER_API_KEY is not set")
    return _post(model, messages, key, json_mode=True)


def _post(model: str, messages: list[dict], key: str, json_mode: bool) -> str:
    body: dict = {"model": model, "temperature": 0, "messages": messages}
    if json_mode:
        body["response_format"] = {"type": "json_object"}
    data = json.dumps(body).encode("utf-8")
    request = Request(
        _URL,
        data=data,
        headers={
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://localhost/signal-desk",
            "X-Title": "signal-desk",
        },
        method="POST",
    )
    try:
        with urlopen(request, timeout=_TIMEOUT) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:500]
        if json_mode and exc.code == 400:
            return _post(model, messages, key, json_mode=False)
        raise OpenRouterError(f"HTTP {exc.code}: {detail}") from exc
    except (URLError, TimeoutError, json.JSONDecodeError) as exc:
        raise OpenRouterError(str(exc)) from exc
    try:
        return _content(payload["choices"][0]["message"])
    except (KeyError, IndexError, TypeError) as exc:
        raise OpenRouterError("response had no message content") from exc
