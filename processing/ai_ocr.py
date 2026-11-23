"""OCR through a vision-capable AI API (Gemini, OpenAI or Anthropic/Claude).

Uses only the standard library (urllib), so no extra dependency is needed.

Settings (environment / .env):
    AI_PROVIDER   gemini | openai | anthropic     (empty = AI disabled)
    AI_API_KEY    the provider's API key
    AI_MODEL      model name (optional, a default is used per provider)
    AI_BASE_URL   override the API address (optional; proxies, testing)
    AI_TIMEOUT    seconds to wait for the API (default 60)
    AI_MAX_MB     largest file to send (default 15)
"""
import base64
import json
import os
import urllib.error
import urllib.request

PROMPT = (
    "Transcribe all text in this document exactly as it appears, keeping line breaks and "
    "reading order. Do not summarize, translate, correct or add anything. "
    "If there is no readable text, reply with an empty response."
)

# Defaults are editable via AI_MODEL; model names change over time.
DEFAULT_MODELS = {
    "gemini": "gemini-2.5-flash",
    "openai": "gpt-4o-mini",
    "anthropic": "claude-sonnet-5-5",
}
DEFAULT_URLS = {
    "gemini": "https://generativelanguage.googleapis.com/v1beta",
    "openai": "https://api.openai.com/v1",
    "anthropic": "https://api.anthropic.com/v1",
}


class AIOcrError(Exception):
    pass


def provider():
    return os.getenv("AI_PROVIDER", "").strip().lower()


def ai_enabled():
    return provider() in DEFAULT_MODELS and bool(os.getenv("AI_API_KEY"))


def _post(url, headers, body):
    req = urllib.request.Request(
        url, data=json.dumps(body).encode(), method="POST",
        headers={"Content-Type": "application/json", **headers},
    )
    try:
        with urllib.request.urlopen(req, timeout=float(os.getenv("AI_TIMEOUT", "60"))) as resp:
            return json.load(resp)
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode(errors="replace")[:300]
        raise AIOcrError(f"API returned HTTP {exc.code}: {detail}") from None
    except (urllib.error.URLError, TimeoutError) as exc:
        raise AIOcrError(f"could not reach the API: {getattr(exc, 'reason', exc)}") from None


def _gemini(model, key, base, mime, b64):
    data = _post(
        f"{base}/models/{model}:generateContent",
        {"x-goog-api-key": key},
        {"contents": [{"parts": [{"text": PROMPT}, {"inline_data": {"mime_type": mime, "data": b64}}]}]},
    )
    parts = data["candidates"][0]["content"]["parts"]
    return "".join(p.get("text", "") for p in parts)


def _openai(model, key, base, mime, b64, filename):
    uri = f"data:{mime};base64,{b64}"
    if mime == "application/pdf":
        doc = {"type": "file", "file": {"filename": filename or "document.pdf", "file_data": uri}}
    else:
        doc = {"type": "image_url", "image_url": {"url": uri}}
    data = _post(
        f"{base}/chat/completions",
        {"Authorization": f"Bearer {key}"},
        {"model": model, "messages": [{"role": "user", "content": [{"type": "text", "text": PROMPT}, doc]}]},
    )
    return data["choices"][0]["message"]["content"] or ""


def _anthropic(model, key, base, mime, b64):
    kind = "document" if mime == "application/pdf" else "image"
    data = _post(
        f"{base}/messages",
        {"x-api-key": key, "anthropic-version": "2023-06-01"},
        {"model": model, "max_tokens": 4096, "messages": [{"role": "user", "content": [
            {"type": kind, "source": {"type": "base64", "media_type": mime, "data": b64}},
            {"type": "text", "text": PROMPT},
        ]}]},
    )
    return "".join(b.get("text", "") for b in data["content"] if b.get("type") == "text")


def ai_extract_text(filename, mime, data):
    """Send one image/PDF to the configured AI and return the transcribed text."""
    if not ai_enabled():
        raise AIOcrError("AI is not configured (set AI_PROVIDER and AI_API_KEY)")
    max_mb = float(os.getenv("AI_MAX_MB", "15"))
    if len(data) > max_mb * 1024 * 1024:
        raise AIOcrError(f"file is larger than {max_mb:g} MB")

    name = provider()
    model = os.getenv("AI_MODEL") or DEFAULT_MODELS[name]
    base = (os.getenv("AI_BASE_URL") or DEFAULT_URLS[name]).rstrip("/")
    key = os.getenv("AI_API_KEY")
    b64 = base64.b64encode(data).decode()

    try:
        if name == "gemini":
            text = _gemini(model, key, base, mime, b64)
        elif name == "openai":
            text = _openai(model, key, base, mime, b64, filename)
        else:
            text = _anthropic(model, key, base, mime, b64)
    except (KeyError, IndexError, TypeError):
        raise AIOcrError("unexpected response format from the API") from None
    return text.strip()
