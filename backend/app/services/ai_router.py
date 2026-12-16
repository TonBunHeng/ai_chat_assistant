from typing import Dict, Any, List, Optional, Iterator
from app.core.config import settings
from app.services.gemini_service import gemini_service, GeminiError

# What to tell the user when Gemini cannot answer, by GeminiError.reason: (English, Khmer).
ERROR_MESSAGES: Dict[str, tuple] = {
    "missing_key": (
        "No Gemini API key is set on the server. Add `GEMINI_API_KEY` to `backend/.env`, or to your host's environment variables (for example Vercel), then restart or redeploy.",
        "ម៉ាស៊ីនមេមិនទាន់មាន Gemini API Key ទេ។ សូមបញ្ចូល `GEMINI_API_KEY` ក្នុង `backend/.env` ឬក្នុង Environment Variables របស់សេវា Hosting (ឧ. Vercel) រួចចាប់ផ្តើមឡើងវិញ ឬ Redeploy។",
    ),
    "invalid_key": (
        "The Gemini API key was rejected. Check `GEMINI_API_KEY` on the server.",
        "Gemini API Key ត្រូវបានបដិសេធ។ សូមពិនិត្យ `GEMINI_API_KEY` នៅលើម៉ាស៊ីនមេ។",
    ),
    "permission": (
        "This Gemini API key isn't allowed to use the model `{model}`.",
        "Gemini API Key នេះមិនមានសិទ្ធិប្រើម៉ូដែល `{model}` ទេ។",
    ),
    "quota_exhausted": (
        "The Gemini API key has used up today's quota on every configured model. Try again later, or turn on billing for the key in Google AI Studio for higher limits.",
        "Gemini API Key បានប្រើអស់កូតាសម្រាប់ថ្ងៃនេះលើគ្រប់ម៉ូដែលហើយ។ សូមព្យាយាមម្តងទៀតពេលក្រោយ ឬបើក Billing សម្រាប់ Key នៅក្នុង Google AI Studio ដើម្បីទទួលបានកូតាខ្ពស់ជាងនេះ។",
    ),
    "rate_limited": (
        "Too many requests to Gemini right now. Wait a moment and try again.",
        "មានសំណើទៅ Gemini ច្រើនពេកនៅពេលនេះ។ សូមរង់ចាំបន្តិច រួចព្យាយាមម្តងទៀត។",
    ),
    "model_not_found": (
        "The model `{model}` wasn't found. Check `GEMINI_MODEL` and `GEMINI_FALLBACK_MODELS` on the server.",
        "រកមិនឃើញម៉ូដែល `{model}` ទេ។ សូមពិនិត្យ `GEMINI_MODEL` និង `GEMINI_FALLBACK_MODELS` នៅលើម៉ាស៊ីនមេ។",
    ),
    "overloaded": (
        "Gemini is temporarily overloaded. Please try again in a moment.",
        "Gemini កំពុងរវល់ខ្លាំងជាបណ្តោះអាសន្ន។ សូមព្យាយាមម្តងទៀតបន្តិចទៀត។",
    ),
    "timeout": (
        "Gemini took too long to answer. Please try again.",
        "Gemini ឆ្លើយយឺតពេក។ សូមព្យាយាមម្តងទៀត។",
    ),
    "connection": (
        "The server couldn't connect to the Gemini API. Check the server's internet connection and try again.",
        "ម៉ាស៊ីនមេមិនអាចភ្ជាប់ទៅ Gemini API បានទេ។ សូមពិនិត្យការតភ្ជាប់អ៊ីនធឺណិតរបស់ម៉ាស៊ីនមេ រួចព្យាយាមម្តងទៀត។",
    ),
    "blocked": (
        "Gemini declined to answer this request. Try rephrasing it.",
        "Gemini មិនព្រមឆ្លើយសំណើនេះទេ។ សូមសាកសួរតាមរបៀបផ្សេង។",
    ),
    "empty": (
        "Gemini returned an empty answer. Please try again.",
        "Gemini មិនបានផ្តល់ចម្លើយទេ។ សូមព្យាយាមម្តងទៀត។",
    ),
    "bad_request": (
        "Gemini couldn't process this request{status}: {detail}",
        "Gemini មិនអាចដំណើរការសំណើនេះបានទេ{status}៖ {detail}",
    ),
    "api_error": (
        "The Gemini API returned an error{status}: {detail}",
        "Gemini API បានផ្ញើកំហុសមកវិញ{status}៖ {detail}",
    ),
    "unknown": (
        "Something went wrong while asking Gemini. Please try again.",
        "មានបញ្ហាពេលសួរ Gemini។ សូមព្យាយាមម្តងទៀត។",
    ),
}


def error_message(err: Optional[GeminiError], is_km: bool) -> str:
    reason = err.reason if err else "unknown"
    en, km = ERROR_MESSAGES.get(reason, ERROR_MESSAGES["unknown"])
    return (km if is_km else en).format(
        model=(err.model if err and err.model else settings.effective_model),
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
        Send the request to Gemini (GEMINI_MODEL, then GEMINI_FALLBACK_MODELS).
        If no model can answer, return a short notice that says why.
        """
        err: Optional[GeminiError] = None
        try:
            gemini_res = gemini_service.generate_with_model(
                prompt=user_prompt,
                system_instruction=system_instruction,
                attachments=attachments
            )
            return {
                "answer": gemini_res["text"].strip(),
                "provider": "gemini",
                "model": gemini_res.get("model", settings.effective_model),
                "fallback_used": False
            }
        except GeminiError as e:
            err = e
        except Exception as e:
            print(f"AIRouter: Gemini call failed ({e}).")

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
        Yield streaming text chunks for the SSE endpoint. If Gemini fails before
        writing anything, yield one notice that says why.
        """
        err: Optional[GeminiError]
        sent_any = False
        try:
            for chunk in gemini_service.generate_stream(
                prompt=user_prompt,
                system_instruction=system_instruction,
                attachments=attachments
            ):
                sent_any = True
                yield chunk
            if sent_any:
                return
            err = GeminiError("empty")
        except GeminiError as e:
            err = e
        except Exception as e:
            print(f"AIRouter: Gemini streaming error: {e}")
            err = None

        # Never tack an error notice onto a half-written answer.
        if sent_any:
            return
        yield self._error_result(err, _is_khmer(language, raw_message, user_prompt))["answer"]

    @staticmethod
    def _error_result(err: Optional[GeminiError], is_km: bool) -> Dict[str, Any]:
        return {
            "answer": error_message(err, is_km),
            "provider": "gemini",
            "model": settings.effective_model,
            "fallback_used": False,
            "error": True,
            "error_reason": err.reason if err else "unknown",
        }


ai_router = AIRouter()
