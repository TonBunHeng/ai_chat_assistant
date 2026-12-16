import json
import time
from typing import Any, Dict, Iterator, List, Optional

import httpx

from app.core.config import settings
from app.core.prompts import SYSTEM_INSTRUCTION

API_BASE = "https://generativelanguage.googleapis.com/v1beta/models"

# Gemini reads these inline; larger files would need the Files API.
INLINE_MEDIA_PREFIXES = ("image/", "audio/", "video/")
INLINE_MEDIA_TYPES = {"application/pdf", "text/plain"}

# Errors worth retrying on the next model in GEMINI_FALLBACK_MODELS: that model
# has its own quota and its own load, so it may well answer.
RETRY_ON_NEXT_MODEL = {"quota_exhausted", "rate_limited", "overloaded", "model_not_found", "timeout", "bad_request"}

# Total time allowed for a small structured-output call such as follow-up
# suggestions, across every model it tries. The caller has its own fallback.
JSON_TIME_BUDGET_SECONDS = 6.0

# finishReason values that mean Gemini withheld the answer.
BLOCKED_FINISH_REASONS = {"SAFETY", "PROHIBITED_CONTENT", "BLOCKLIST", "SPII", "RECITATION", "IMAGE_SAFETY"}


class GeminiError(Exception):
    """Why Gemini could not answer. `reason` is one of:
    missing_key, invalid_key, permission, quota_exhausted, rate_limited, model_not_found,
    overloaded, timeout, connection, blocked, bad_request, empty, api_error."""

    def __init__(self, reason: str, detail: str = "", status: Optional[int] = None, model: str = ""):
        super().__init__(f"{reason}: {detail}" if detail else reason)
        self.reason = reason
        self.detail = detail
        self.status = status
        self.model = model


def classify_http_error(status: int, body: Any, model: str) -> GeminiError:
    """Turn a non-200 Gemini response into a GeminiError with a reason the app can show."""
    error = body.get("error", {}) if isinstance(body, dict) else {}
    message = (error.get("message") or (body if isinstance(body, str) else "") or "").strip()
    details = json.dumps(error.get("details", []))

    if status == 400 and ("API_KEY_INVALID" in details or "api key not valid" in message.lower()):
        return GeminiError("invalid_key", message, status, model)
    if status == 401:
        return GeminiError("invalid_key", message, status, model)
    if status == 403:
        return GeminiError("permission", message, status, model)
    if status == 404:
        return GeminiError("model_not_found", message, status, model)
    if status == 429:
        # Per-day quotas (the free tier has these) don't come back for hours.
        reason = "quota_exhausted" if "PerDay" in details else "rate_limited"
        return GeminiError(reason, message, status, model)
    if status in (500, 502, 503, 504):
        return GeminiError("overloaded", message, status, model)
    if status == 400:
        return GeminiError("bad_request", message, status, model)
    return GeminiError("api_error", message, status, model)


class GeminiService:
    def __init__(self):
        self._client: Optional[httpx.Client] = None

    @property
    def model(self) -> str:
        return settings.effective_model

    def is_available(self) -> bool:
        return bool(settings.GEMINI_API_KEY.strip())

    def _get_client(self) -> httpx.Client:
        if self._client is None:
            self._client = httpx.Client(
                timeout=httpx.Timeout(float(settings.GEMINI_TIMEOUT_SECONDS), connect=10.0),
            )
        return self._client

    def _headers(self) -> Dict[str, str]:
        # The key goes in a header, not the URL, so it never shows up in logs.
        return {"x-goog-api-key": settings.GEMINI_API_KEY.strip(), "Content-Type": "application/json"}

    @staticmethod
    def _build_parts(prompt: str, attachments: Optional[List[Dict[str, Any]]]) -> List[Dict[str, Any]]:
        parts: List[Dict[str, Any]] = []
        for att in attachments or []:
            data = att.get("data") or att.get("base64")
            if not data:
                continue
            mime = (att.get("type") or att.get("mime_type") or "image/jpeg").lower()
            if "," in data:  # strip a data-URL prefix such as "data:image/png;base64,"
                data = data.split(",", 1)[1]
            if mime.startswith(INLINE_MEDIA_PREFIXES) or mime in INLINE_MEDIA_TYPES:
                parts.append({"inlineData": {"mimeType": mime, "data": data}})
            else:
                print(f"GeminiService: skipping unsupported attachment type {mime}")
        parts.append({"text": prompt})
        return parts

    @staticmethod
    def _generation_config(model: str, max_tokens: Optional[int], output_schema: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        config: Dict[str, Any] = {"maxOutputTokens": max_tokens or settings.GEMINI_MAX_TOKENS}
        level = settings.GEMINI_THINKING_LEVEL.strip().lower()
        # thinkingLevel is a Gemini 3+ setting; older models reject it.
        if level and not model.startswith(("gemini-1", "gemini-2", "gemma")):
            config["thinkingConfig"] = {"thinkingLevel": level}
        if output_schema:
            config["responseMimeType"] = "application/json"
            config["responseJsonSchema"] = output_schema
        return config

    def _request_body(
        self,
        model: str,
        prompt: str,
        system_instruction: Optional[str],
        attachments: Optional[List[Dict[str, Any]]],
        max_tokens: Optional[int] = None,
        output_schema: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        return {
            "systemInstruction": {"parts": [{"text": system_instruction or SYSTEM_INSTRUCTION}]},
            "contents": [{"role": "user", "parts": self._build_parts(prompt, attachments)}],
            "generationConfig": self._generation_config(model, max_tokens, output_schema),
        }

    @staticmethod
    def _text_of(payload: Dict[str, Any]) -> str:
        candidates = payload.get("candidates") or []
        if not candidates:
            return ""
        parts = candidates[0].get("content", {}).get("parts", []) or []
        # Skip thought summaries; keep only the answer.
        return "".join(p.get("text", "") for p in parts if p.get("text") and not p.get("thought"))

    @staticmethod
    def _blocked_reason(payload: Dict[str, Any]) -> Optional[str]:
        block = (payload.get("promptFeedback") or {}).get("blockReason")
        if block:
            return block
        candidates = payload.get("candidates") or []
        finish = candidates[0].get("finishReason") if candidates else None
        return finish if finish in BLOCKED_FINISH_REASONS else None

    @staticmethod
    def _parse_body(response: httpx.Response) -> Any:
        try:
            return response.json()
        except ValueError:
            return response.text

    def _generate_once(self, model: str, body: Dict[str, Any], timeout: Optional[float] = None) -> Dict[str, str]:
        # httpx uses the client's timeout when this is left out.
        extra = {"timeout": httpx.Timeout(timeout)} if timeout else {}
        try:
            res = self._get_client().post(f"{API_BASE}/{model}:generateContent", headers=self._headers(), json=body, **extra)
        except httpx.TimeoutException as e:
            raise GeminiError("timeout", str(e), model=model) from e
        except httpx.HTTPError as e:
            raise GeminiError("connection", str(e), model=model) from e

        payload = self._parse_body(res)
        if res.status_code != 200:
            raise classify_http_error(res.status_code, payload, model)
        if not isinstance(payload, dict):
            raise GeminiError("api_error", "response was not JSON", res.status_code, model)

        blocked = self._blocked_reason(payload)
        text = self._text_of(payload).strip()
        if not text:
            if blocked:
                raise GeminiError("blocked", blocked, model=model)
            finish = (payload.get("candidates") or [{}])[0].get("finishReason")
            raise GeminiError("empty", f"finishReason={finish}", model=model)
        return {"text": text, "model": payload.get("modelVersion") or model}

    def _run_with_fallback(self, models: List[str], attempt) -> Any:
        """Call attempt(model) on each model in turn until one answers.
        Retry on quota, load and model errors; stop on key and permission errors."""
        if not self.is_available():
            raise GeminiError("missing_key")
        last: Optional[GeminiError] = None
        for model in models:
            try:
                return attempt(model)
            except GeminiError as e:
                print(f"GeminiService: {model} -> {e.reason} ({e.status or '-'}): {e.detail[:200]}")
                last = e
                if e.reason not in RETRY_ON_NEXT_MODEL:
                    break
        raise last or GeminiError("api_error", "no model configured")

    def generate_with_model(
        self,
        prompt: str,
        system_instruction: Optional[str] = None,
        attachments: Optional[List[Dict[str, Any]]] = None,
        output_schema: Optional[Dict[str, Any]] = None,
        models: Optional[List[str]] = None,
        max_tokens: Optional[int] = None,
        timeout: Optional[float] = None,
    ) -> Dict[str, str]:
        """Return {'text': str, 'model': str}. Raise GeminiError if no model could answer.
        `timeout` is seconds per model; default GEMINI_TIMEOUT_SECONDS."""
        return self._run_with_fallback(
            models or settings.model_chain,
            lambda model: self._generate_once(
                model,
                self._request_body(model, prompt, system_instruction, attachments, max_tokens, output_schema),
                timeout,
            ),
        )

    def _stream_once(self, model: str, body: Dict[str, Any]) -> Iterator[str]:
        """Yield text chunks from one model. Raise GeminiError only before the first chunk."""
        url = f"{API_BASE}/{model}:streamGenerateContent?alt=sse"
        sent_any = False
        try:
            with self._get_client().stream("POST", url, headers=self._headers(), json=body) as res:
                if res.status_code != 200:
                    res.read()
                    raise classify_http_error(res.status_code, self._parse_body(res), model)
                blocked: Optional[str] = None
                for line in res.iter_lines():
                    if not line.startswith("data:"):
                        continue
                    try:
                        payload = json.loads(line[5:].strip())
                    except json.JSONDecodeError:
                        continue
                    blocked = self._blocked_reason(payload) or blocked
                    text = self._text_of(payload)
                    if text:
                        sent_any = True
                        yield text
                if not sent_any:
                    raise GeminiError("blocked", blocked, model=model) if blocked else GeminiError("empty", model=model)
                if blocked:
                    print(f"GeminiService: {model} stream stopped early ({blocked}).")
        except httpx.TimeoutException as e:
            if sent_any:
                print(f"GeminiService: {model} stream timed out after partial answer.")
                return
            raise GeminiError("timeout", str(e), model=model) from e
        except httpx.HTTPError as e:
            if sent_any:
                print(f"GeminiService: {model} stream dropped after partial answer ({e}).")
                return
            raise GeminiError("connection", str(e), model=model) from e

    def generate_stream(
        self,
        prompt: str,
        system_instruction: Optional[str] = None,
        attachments: Optional[List[Dict[str, Any]]] = None,
    ) -> Iterator[str]:
        """Yield text chunks as Gemini writes them.

        If a model fails before any text arrives, the next model in the chain is tried.
        Raise GeminiError if every model fails. A failure after some text was sent is
        logged and ends the stream, keeping what was sent.
        """
        if not self.is_available():
            raise GeminiError("missing_key")
        last: Optional[GeminiError] = None
        for model in settings.model_chain:
            body = self._request_body(model, prompt, system_instruction, attachments)
            try:
                yield from self._stream_once(model, body)
                return
            except GeminiError as e:
                # _stream_once raises only before its first chunk, so nothing was sent yet.
                print(f"GeminiService: stream {model} -> {e.reason} ({e.status or '-'}): {e.detail[:200]}")
                last = e
                if e.reason not in RETRY_ON_NEXT_MODEL:
                    break
        raise last or GeminiError("api_error", "no model configured")

    def generate_json(
        self,
        prompt: str,
        system_instruction: str,
        schema: Dict[str, Any],
    ) -> Optional[Dict[str, Any]]:
        """Return a dict that matches `schema`, using structured output, or None on failure.

        Runs on the light model chain so it doesn't spend the main model's quota. This is a
        side job with its own fallback in the caller, so it gets JSON_TIME_BUDGET_SECONDS in
        total: each model waits only for whatever time is left, then None is returned.
        """
        if not self.is_available():
            return None
        deadline = time.monotonic() + JSON_TIME_BUDGET_SECONDS
        for model in settings.light_model_chain[:3]:
            remaining = deadline - time.monotonic()
            if remaining < 0.5:
                print("GeminiService: JSON call ran out of time, using caller's fallback.")
                return None
            body = self._request_body(model, prompt, system_instruction, None, 1024, schema)
            try:
                res = self._generate_once(model, body, timeout=remaining)
            except GeminiError as e:
                print(f"GeminiService: JSON {model} -> {e.reason} ({e.status or '-'}): {e.detail[:200]}")
                if e.reason not in RETRY_ON_NEXT_MODEL:
                    return None
                continue
            try:
                return json.loads(res["text"])
            except json.JSONDecodeError:
                return None
        return None


gemini_service = GeminiService()
