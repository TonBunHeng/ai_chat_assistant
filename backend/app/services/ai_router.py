from typing import Dict, Any, List, Optional, Iterator
from app.core.config import settings
from app.services.claude_service import claude_service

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
        attachments: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        """
        Send the request to Claude (see CLAUDE_MODEL). If Claude cannot answer,
        return a short notice explaining why.
        """
        claude_ready = claude_service.is_available()

        # 1. Primary: Claude
        if claude_ready:
            try:
                claude_res = claude_service.generate_with_model(
                    prompt=user_prompt,
                    system_instruction=system_instruction,
                    attachments=attachments
                )
                if claude_res and claude_res.get("text") and len(claude_res["text"].strip()) > 3:
                    return {
                        "answer": claude_res["text"].strip(),
                        "provider": "anthropic",
                        "model": claude_res.get("model", settings.effective_model),
                        "fallback_used": False
                    }
            except Exception as e:
                print(f"AIRouter: Claude call failed ({e}).")

        is_km = any(0x1780 <= ord(c) <= 0x17FF for c in (user_prompt or raw_message))

        # 2. Notice when the key is missing or Claude cannot be reached
        if not claude_ready:
            err_msg = (
                "សូមកំណត់ Anthropic API Key (ANTHROPIC_API_KEY) ដើម្បីប្រើប្រាស់ AngkorVers AI។"
                if is_km
                else "Please set a valid Anthropic API key (ANTHROPIC_API_KEY) to enable AngkorVers AI."
            )
        else:
            err_msg = (
                "សេវាកម្ម AI (Claude) កំពុងជួបបញ្ហាតភ្ជាប់បណ្តាញ។ សូមពិនិត្យការតភ្ជាប់អ៊ីនធឺណិតរបស់អ្នក រួចព្យាយាមម្តងទៀត។"
                if is_km
                else "The AI service (Claude) could not be reached. Please check your connection and try again."
            )

        return {
            "answer": err_msg,
            "provider": "anthropic",
            "model": settings.effective_model,
            "fallback_used": False,
            "error": True
        }

    def route_stream(
        self,
        user_prompt: str,
        system_instruction: str,
        conversation_history: List[Dict[str, str]],
        intent: str = "general_qa",
        raw_message: str = "",
        context_snippet: Optional[str] = None,
        attachments: Optional[List[Dict[str, Any]]] = None
    ) -> Iterator[str]:
        """
        Yield streaming text chunks for the SSE endpoint.
        """
        if claude_service.is_available():
            try:
                stream_gen = claude_service.generate_stream(
                    prompt=user_prompt,
                    system_instruction=system_instruction,
                    attachments=attachments
                )
                streamed_anything = False
                for chunk in stream_gen:
                    if chunk:
                        streamed_anything = True
                        yield chunk
                if streamed_anything:
                    return
            except Exception as e:
                print(f"AIRouter: Claude streaming error: {e}")

        # Fallback to route_request and yield as single block
        res = self.route_request(
            user_prompt=user_prompt,
            system_instruction=system_instruction,
            conversation_history=conversation_history,
            intent=intent,
            raw_message=raw_message,
            context_snippet=context_snippet,
            attachments=attachments
        )
        yield res.get("answer", "")

ai_router = AIRouter()
