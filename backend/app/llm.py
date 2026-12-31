"""Thin wrapper around the Gemini proxy (google-genai SDK + base_url override).
Every call returns usage so the cost tracker can log it - no call bypasses this."""
from google import genai
from google.genai import types

from .config import settings

_client: genai.Client | None = None


def get_client() -> genai.Client:
    global _client
    if _client is None:
        if not settings.gemini_api_key:
            raise RuntimeError(
                "GEMINI_FDE_TALENT_HUNT_KEY is not set. Copy .env.example to .env "
                "and paste your key.")
        _client = genai.Client(
            api_key=settings.gemini_api_key,
            http_options={"base_url": settings.gemini_base_url},
        )
    return _client


def _usage(resp) -> tuple[int, int]:
    um = getattr(resp, "usage_metadata", None)
    if not um:
        return (0, 0)
    return (um.prompt_token_count or 0, um.candidates_token_count or 0)


def _contents(messages: list[dict]) -> list[dict]:
    """messages: [{'role': 'user'|'model', 'parts': [{'text': ...}]}]"""
    out = []
    for m in messages:
        role = "model" if m.get("role") in ("model", "assistant") else "user"
        text = "".join(p.get("text", "") for p in m.get("parts", []))
        if text.strip():
            out.append({"role": role, "parts": [{"text": text}]})
    return out


async def generate(system: str, messages: list[dict], model: str | None = None,
                   json_mode: bool = False, temperature: float = 0.3) -> tuple[str, tuple[int, int]]:
    """One-shot generation. Returns (text, (input_tokens, output_tokens))."""
    cfg = types.GenerateContentConfig(
        system_instruction=system, temperature=temperature)
    if json_mode:
        cfg.response_mime_type = "application/json"
    resp = await get_client().aio.models.generate_content(
        model=model or settings.chat_model,
        contents=_contents(messages),
        config=cfg,
    )
    return (resp.text or "", _usage(resp))


async def generate_stream(system: str, messages: list[dict], model: str | None = None,
                          temperature: float = 0.3, usage_out: dict | None = None):
    """Streaming generation. Yields text chunks; when done, usage_out['usage']
    holds (input_tokens, output_tokens) from the final chunk."""
    cfg = types.GenerateContentConfig(
        system_instruction=system, temperature=temperature)
    stream = await get_client().aio.models.generate_content_stream(
        model=model or settings.chat_model,
        contents=_contents(messages),
        config=cfg,
    )
    async for resp in stream:
        text = getattr(resp, "text", None)
        if text:
            yield text
        if usage_out is not None and getattr(resp, "usage_metadata", None):
            usage_out["usage"] = _usage(resp)


async def embed(texts: list[str]) -> list[list[float]]:
    """Embeddings via gemini-embedding-001 (batches of up to 100 texts)."""
    res = await get_client().aio.models.embed_content(
        model=settings.embed_model, contents=texts)
    return [e.values for e in res.embeddings]
