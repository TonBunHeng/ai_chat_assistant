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
    ) -> Optional[Dict[str, str]]:
        """Return {'text': str, 'model': str}, or None if Claude could not answer."""
        if not self.is_available():
            return None
        params = self._request_params(prompt, system_instruction, attachments, effort)
        if output_schema:
            params["output_config"]["format"] = {"type": "json_schema", "schema": output_schema}
        try:
            message = self._get_client().beta.messages.create(**params)
        except anthropic.AuthenticationError:
            print("ClaudeService: ANTHROPIC_API_KEY was rejected (401).")
            return None
        except anthropic.PermissionDeniedError as e:
            print(f"ClaudeService: key lacks permission for {self.model}: {e.message}")
            return None
        except anthropic.NotFoundError:
            print(f"ClaudeService: model {self.model} not found.")
            return None
        except anthropic.RateLimitError:
            print("ClaudeService: still rate limited after retries.")
            return None
        except anthropic.APIStatusError as e:
            print(f"ClaudeService: API error {e.status_code}: {e.message}")
            return None
        except anthropic.APIConnectionError as e:
            print(f"ClaudeService: connection error: {e}")
            return None

        if message.stop_reason == "refusal":
            print(f"ClaudeService: request declined ({getattr(message.stop_details, 'category', None)}).")
            return None
        text = self._text_of(message)
        return {"text": text, "model": message.model} if text else None

    def generate_stream(
        self,
        prompt: str,
        system_instruction: Optional[str] = None,
        attachments: Optional[List[Dict[str, Any]]] = None,
    ) -> Iterator[str]:
        """Yield text chunks as Claude writes them. Yields nothing if the call fails before any text."""
        if not self.is_available():
            return
        params = self._request_params(prompt, system_instruction, attachments)
        try:
            with self._get_client().beta.messages.stream(**params) as stream:
                for text in stream.text_stream:
                    if text:
                        yield text
                final = stream.get_final_message()
            if final.stop_reason == "refusal":
                print(f"ClaudeService: stream declined ({getattr(final.stop_details, 'category', None)}).")
        except anthropic.APIError as e:
            # Callers fall back to a non-streaming call when nothing was streamed.
            print(f"ClaudeService: stream error: {e}")

    def generate_json(
        self,
        prompt: str,
        system_instruction: str,
        schema: Dict[str, Any],
        effort: str = "low",
    ) -> Optional[Dict[str, Any]]:
        """Return a dict that matches `schema`, using structured outputs."""
        res = self.generate_with_model(prompt, system_instruction, effort=effort, output_schema=schema)
        if not res:
            return None
        try:
            return json.loads(res["text"])
        except json.JSONDecodeError:
            return None


claude_service = ClaudeService()
