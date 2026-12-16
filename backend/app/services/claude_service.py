import json
from typing import Any, Dict, Iterator, List, Optional

import anthropic

from app.core.config import settings
from app.core.prompts import SYSTEM_INSTRUCTION

# Server-side refusal fallback: if Claude's safety classifiers decline a request,
# the API re-runs it on Anthropic's recommended fallback model in the same call.
FALLBACK_BETA = "server-side-fallback-2026-07-01"

# Claude accepts these image types; PDFs go in a document block.
IMAGE_MEDIA_TYPES = {"image/jpeg", "image/png", "image/gif", "image/webp"}


class ClaudeError(Exception):
    """Why Claude could not answer. `reason` is one of:
    missing_key, invalid_key, no_credits, permission, model_not_found, rate_limited,
    overloaded, timeout, connection, refused, empty, api_error."""

    def __init__(self, reason: str, detail: str = "", status: Optional[int] = None):
        super().__init__(f"{reason}: {detail}" if detail else reason)
        self.reason = reason
        self.detail = detail
        self.status = status


def classify_error(e: anthropic.APIError) -> ClaudeError:
    """Turn an SDK exception into a ClaudeError with a reason the app can show."""
    # APITimeoutError is a subclass of APIConnectionError, so check it first.
    if isinstance(e, anthropic.APITimeoutError):
        return ClaudeError("timeout", str(e))
    if isinstance(e, anthropic.APIConnectionError):
        return ClaudeError("connection", str(e))
    if isinstance(e, anthropic.APIStatusError):
        message = e.message or ""
        status = e.status_code
        if status == 401:
            return ClaudeError("invalid_key", message, status)
        if "credit balance" in message.lower():
            return ClaudeError("no_credits", message, status)
        if status == 403:
            return ClaudeError("permission", message, status)
        if status == 404:
            return ClaudeError("model_not_found", message, status)
        if status == 429:
            return ClaudeError("rate_limited", message, status)
        if status in (500, 502, 503, 504, 529):
            return ClaudeError("overloaded", message, status)
        return ClaudeError("api_error", message, status)
    return ClaudeError("api_error", str(e))


class ClaudeService:
    def __init__(self):
        self._client: Optional[anthropic.Anthropic] = None

    @property
    def model(self) -> str:
        return settings.effective_model

    def is_available(self) -> bool:
        return bool(settings.ANTHROPIC_API_KEY.strip())

    def _get_client(self) -> anthropic.Anthropic:
        if self._client is None:
            self._client = anthropic.Anthropic(
                api_key=settings.ANTHROPIC_API_KEY.strip() or None,
                timeout=float(settings.CLAUDE_TIMEOUT_SECONDS),
                max_retries=2,
            )
        return self._client

    def _request_params(
        self,
        prompt: str,
        system_instruction: Optional[str],
        attachments: Optional[List[Dict[str, Any]]] = None,
        effort: Optional[str] = None,
        max_tokens: Optional[int] = None,
    ) -> Dict[str, Any]:
        params: Dict[str, Any] = {
            "model": self.model,
            "max_tokens": max_tokens or settings.CLAUDE_MAX_TOKENS,
            "system": system_instruction or SYSTEM_INSTRUCTION,
            "messages": [{"role": "user", "content": self._build_content(prompt, attachments)}],
            "output_config": {"effort": effort or settings.CLAUDE_EFFORT},
        }
        # Haiku has no server-side fallback; every other current model does.
        if not self.model.startswith("claude-haiku"):
            params["betas"] = [FALLBACK_BETA]
            params["fallbacks"] = "default"
        return params

    @staticmethod
    def _build_content(prompt: str, attachments: Optional[List[Dict[str, Any]]]) -> List[Dict[str, Any]]:
        blocks: List[Dict[str, Any]] = []
        for att in attachments or []:
            data = att.get("data") or att.get("base64")
            if not data:
                continue
            mime = (att.get("type") or att.get("mime_type") or "image/jpeg").lower()
            if "," in data:  # strip a data-URL prefix such as "data:image/png;base64,"
                data = data.split(",", 1)[1]
            if mime in IMAGE_MEDIA_TYPES:
                blocks.append({"type": "image", "source": {"type": "base64", "media_type": mime, "data": data}})
            elif mime == "application/pdf":
                blocks.append({"type": "document", "source": {"type": "base64", "media_type": mime, "data": data}})
            else:
                print(f"ClaudeService: skipping unsupported attachment type {mime}")
        blocks.append({"type": "text", "text": prompt})
        return blocks

    @staticmethod
    def _text_of(message) -> str:
        return "".join(b.text for b in message.content if b.type == "text").strip()

    def generate_with_model(
        self,
        prompt: str,
        system_instruction: Optional[str] = None,
        attachments: Optional[List[Dict[str, Any]]] = None,
        effort: Optional[str] = None,
        output_schema: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, str]:
        """Return {'text': str, 'model': str}. Raise ClaudeError if Claude could not answer."""
        if not self.is_available():
            raise ClaudeError("missing_key")
        params = self._request_params(prompt, system_instruction, attachments, effort)
        if output_schema:
            params["output_config"]["format"] = {"type": "json_schema", "schema": output_schema}
        try:
            message = self._get_client().beta.messages.create(**params)
        except anthropic.APIError as e:
            err = classify_error(e)
            print(f"ClaudeService: {err.reason} ({err.status or '-'}): {err.detail}")
            raise err from e

        if message.stop_reason == "refusal":
            category = getattr(message.stop_details, "category", None)
            print(f"ClaudeService: request declined ({category}).")
            raise ClaudeError("refused", str(category or ""))
        text = self._text_of(message)
        if not text:
            raise ClaudeError("empty", f"stop_reason={message.stop_reason}")
        return {"text": text, "model": message.model}

    def generate_stream(
        self,
        prompt: str,
        system_instruction: Optional[str] = None,
        attachments: Optional[List[Dict[str, Any]]] = None,
    ) -> Iterator[str]:
        """Yield text chunks as Claude writes them.

        Raise ClaudeError if the call fails before any text arrives. A failure after
        some text was sent is logged and ends the stream, keeping what was sent.
        """
        if not self.is_available():
            raise ClaudeError("missing_key")
        params = self._request_params(prompt, system_instruction, attachments)
        sent_any = False
        try:
            with self._get_client().beta.messages.stream(**params) as stream:
                for text in stream.text_stream:
                    if text:
                        sent_any = True
                        yield text
                final = stream.get_final_message()
        except anthropic.APIError as e:
            err = classify_error(e)
            print(f"ClaudeService: stream {err.reason} ({err.status or '-'}): {err.detail}")
            if sent_any:
                return
            raise err from e

        if final.stop_reason == "refusal":
            category = getattr(final.stop_details, "category", None)
            print(f"ClaudeService: stream declined ({category}).")
            if not sent_any:
                raise ClaudeError("refused", str(category or ""))

    def generate_json(
        self,
        prompt: str,
        system_instruction: str,
        schema: Dict[str, Any],
        effort: str = "low",
    ) -> Optional[Dict[str, Any]]:
        """Return a dict that matches `schema`, using structured outputs, or None on failure."""
        try:
            res = self.generate_with_model(prompt, system_instruction, effort=effort, output_schema=schema)
        except ClaudeError:
            return None
        try:
            return json.loads(res["text"])
        except json.JSONDecodeError:
            return None


claude_service = ClaudeService()
