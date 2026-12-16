from typing import Dict, Any, List, Optional, Iterator
from app.core.config import settings
from app.services.claude_service import claude_service, ClaudeError

# What to tell the user when Claude cannot answer, by ClaudeError.reason: (English, Khmer).
ERROR_MESSAGES: Dict[str, tuple] = {
    "missing_key": (
        "No Anthropic API key is set on the server. Add `ANTHROPIC_API_KEY` to `backend/.env`, or to your host's environment variables (for example Vercel), then restart or redeploy.",
        "ម៉ាស៊ីនមេមិនទាន់មាន Anthropic API Key ទេ។ សូមបញ្ចូល `ANTHROPIC_API_KEY` ក្នុង `backend/.env` ឬក្នុង Environment Variables របស់សេវា Hosting (ឧ. Vercel) រួចចាប់ផ្តើមឡើងវិញ ឬ Redeploy។",
    ),
    "invalid_key": (
        "The Anthropic API key was rejected. Check `ANTHROPIC_API_KEY` on the server.",
        "Anthropic API Key ត្រូវបានបដិសេធ។ សូមពិនិត្យ `ANTHROPIC_API_KEY` នៅលើម៉ាស៊ីនមេ។",
    ),
    "no_credits": (
        "The Anthropic account is out of API credits. Add credits under Plans & Billing at platform.claude.com, then try again.",
        "គណនី Anthropic អស់ក្រេឌីត API ហើយ។ សូមបញ្ចូលក្រេឌីតនៅ Plans & Billing លើ platform.claude.com រួចព្យាយាមម្តងទៀត។",
    ),
    "permission": (
        "This API key isn't allowed to use the model `{model}`.",
        "API Key នេះមិនមានសិទ្ធិប្រើម៉ូដែល `{model}` ទេ។",
    ),
    "model_not_found": (
        "The model `{model}` wasn't found. Check `CLAUDE_MODEL` on the server.",
        "រកមិនឃើញម៉ូដែល `{model}` ទេ។ សូមពិនិត្យ `CLAUDE_MODEL` នៅលើម៉ាស៊ីនមេ។",
    ),
    "rate_limited": (
        "Too many requests to Claude right now. Wait a moment and try again.",
        "មានសំណើទៅ Claude ច្រើនពេកនៅពេលនេះ។ សូមរង់ចាំបន្តិច រួចព្យាយាមម្តងទៀត។",
    ),
    "overloaded": (
        "Claude is temporarily overloaded. Please try again in a moment.",
        "Claude កំពុងរវល់ខ្លាំងជាបណ្តោះអាសន្ន។ សូមព្យាយាមម្តងទៀតបន្តិចទៀត។",
    ),
    "timeout": (
        "Claude took too long to answer. Please try again.",
        "Claude ឆ្លើយយឺតពេក។ សូមព្យាយាមម្តងទៀត។",
    ),
    "connection": (
        "The server couldn't connect to the Claude API. Check the server's internet connection and try again.",
        "ម៉ាស៊ីនមេមិនអាចភ្ជាប់ទៅ Claude API បានទេ។ សូមពិនិត្យការតភ្ជាប់អ៊ីនធឺណិតរបស់ម៉ាស៊ីនមេ រួចព្យាយាមម្តងទៀត។",
    ),
    "refused": (
        "Claude declined to answer this request. Try rephrasing it.",
        "Claude មិនព្រមឆ្លើយសំណើនេះទេ។ សូមសាកសួរតាមរបៀបផ្សេង។",
    ),
    "empty": (
        "Claude returned an empty answer. Please try again.",
        "Claude មិនបានផ្តល់ចម្លើយទេ។ សូមព្យាយាមម្តងទៀត។",
    ),
    "api_error": (
        "The Claude API returned an error{status}: {detail}",
        "Claude API បានផ្ញើកំហុសមកវិញ{status}៖ {detail}",
    ),
    "unknown": (
        "Something went wrong while asking Claude. Please try again.",
        "មានបញ្ហាពេលសួរ Claude។ សូមព្យាយាមម្តងទៀត។",
    ),
}


def error_message(err: Optional[ClaudeError], is_km: bool) -> str:
    reason = err.reason if err else "unknown"
    en, km = ERROR_MESSAGES.get(reason, ERROR_MESSAGES["unknown"])
    return (km if is_km else en).format(
        model=settings.effective_model,
        status=f" ({err.status})" if err and err.status else "",
        detail=(err.detail if err else "") or "unknown error",
    )


def _is_khmer(language: Optional[str], *texts: Optional[str]) -> bool:
    """Prefer the language the caller chose; else look for Khmer script in the user's own words."""
    if language:
        return "km" in language
    text = next((t for t in texts if t), "")
    return any(0x1780 <= ord(c) <= 0x17FF for c in text)


class AIRouter:
    def route_request(
        self,
        user_prompt: str,
        system_instruction: str,
        conversation_history: List[Dict[str, str]],
        intent: str = "general_qa",
        requires_real_time: bool = False,
        local_knowledge_sufficient: bool = False,
        raw_message: str = "",
        context_snippet: Optional[str] = None,
        attachments: Optional[List[Dict[str, Any]]] = None,
        language: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Send the request to Claude (see CLAUDE_MODEL). If Claude cannot answer,
        return a short notice that says why.
        """
        err: Optional[ClaudeError] = None
        try:
            claude_res = claude_service.generate_with_model(
                prompt=user_prompt,
                system_instruction=system_instruction,
                attachments=attachments
            )
            return {
                "answer": claude_res["text"].strip(),
                "provider": "anthropic",
                "model": claude_res.get("model", settings.effective_model),
                "fallback_used": False
            }
        except ClaudeError as e:
            err = e
        except Exception as e:
            print(f"AIRouter: Claude call failed ({e}).")

        return self._error_result(err, _is_khmer(language, raw_message, user_prompt))

    def route_stream(
        self,
        user_prompt: str,
        system_instruction: str,
        conversation_history: List[Dict[str, str]],
        intent: str = "general_qa",
        raw_message: str = "",
        context_snippet: Optional[str] = None,
        attachments: Optional[List[Dict[str, Any]]] = None,
        language: Optional[str] = None,
    ) -> Iterator[str]:
        """
        Yield streaming text chunks for the SSE endpoint. If Claude fails before
        writing anything, yield one notice that says why.
        """
        err: Optional[ClaudeError]
        sent_any = False
        try:
            for chunk in claude_service.generate_stream(
                prompt=user_prompt,
                system_instruction=system_instruction,
                attachments=attachments
            ):
                sent_any = True
                yield chunk
            if sent_any:
                return
            err = ClaudeError("empty")
        except ClaudeError as e:
            err = e
        except Exception as e:
            print(f"AIRouter: Claude streaming error: {e}")
            err = None

        # Never tack an error notice onto a half-written answer.
        if sent_any:
            return
        yield self._error_result(err, _is_khmer(language, raw_message, user_prompt))["answer"]

    @staticmethod
    def _error_result(err: Optional[ClaudeError], is_km: bool) -> Dict[str, Any]:
        return {
            "answer": error_message(err, is_km),
            "provider": "anthropic",
            "model": settings.effective_model,
            "fallback_used": False,
            "error": True,
            "error_reason": err.reason if err else "unknown",
        }


ai_router = AIRouter()
