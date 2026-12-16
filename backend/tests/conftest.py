"""Keep the test suite off the real Gemini API.

Every Gemini call the app makes goes through gemini_service's HTTP client. For the
whole test session that client is swapped for a fake that answers locally, so tests
never spend the API key's quota, never need network access to Google, and get the
same answer on every run. Follow-up suggestions use the app's built-in suggestion
engine, which is what the suggestion tests check.
"""
import json
import re

import httpx
import pytest

KHMER = re.compile(r"[ក-៿]")

FAKE_ANSWER_EN = "Fake Gemini answer for tests: Cambodia has many wonderful places to visit, including Angkor Wat."
FAKE_ANSWER_KM = "ចម្លើយសាកល្បងពី Gemini៖ ប្រទេសកម្ពុជាមានកន្លែងទេសចរណ៍ល្អៗជាច្រើន រួមទាំងប្រាសាទអង្គរវត្ត។"


def _answer_for(request: httpx.Request) -> str:
    body = json.loads(request.content or b"{}")
    prompt = " ".join(
        part.get("text", "")
        for content in body.get("contents", [])
        for part in content.get("parts", [])
    )
    return FAKE_ANSWER_KM if KHMER.search(prompt) else FAKE_ANSWER_EN


def _payload(text: str, model: str) -> dict:
    return {
        "candidates": [{"content": {"role": "model", "parts": [{"text": text}]}, "finishReason": "STOP"}],
        "modelVersion": model,
    }


def fake_gemini_api(request: httpx.Request) -> httpx.Response:
    """Answer a Gemini REST call the way the real API would, without leaving the machine."""
    model, _, method = request.url.path.rsplit("/", 1)[-1].partition(":")
    text = _answer_for(request)
    if method == "streamGenerateContent":
        words = text.split(" ")
        chunks = [w + (" " if i < len(words) - 1 else "") for i, w in enumerate(words)]
        sse = "".join(f"data: {json.dumps(_payload(c, model))}\r\n\r\n" for c in chunks)
        return httpx.Response(200, content=sse.encode("utf-8"), headers={"content-type": "text/event-stream"})
    if method == "generateContent":
        return httpx.Response(200, json=_payload(text, model))
    return httpx.Response(404, json={"error": {"code": 404, "message": f"fake Gemini API has no {method}"}})


@pytest.fixture(autouse=True, scope="session")
def no_real_gemini_calls():
    from app.core.config import settings
    from app.services.gemini_service import gemini_service

    with pytest.MonkeyPatch.context() as mp:
        # A placeholder key, so tests run the same with or without a real key in .env.
        mp.setattr(settings, "GEMINI_API_KEY", "test-key-not-real")
        mp.setattr(gemini_service, "_client", httpx.Client(transport=httpx.MockTransport(fake_gemini_api)))
        # No structured output from the fake: suggestions come from the built-in engine.
        mp.setattr(gemini_service, "generate_json", lambda *args, **kwargs: None)
        yield
