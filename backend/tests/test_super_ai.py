import pytest
from app.services.tourism_service import tourism_service
from app.services.intent_service import intent_service
from app.services.memory_service import memory_service
from app.services.rag_service import rag_service

def test_25_provinces_coverage():
    """Verify all 25 first-level administrative units of Cambodia are loaded with full details."""
    provinces_data = tourism_service.get_dataset("provinces")
    assert len(provinces_data) == 25, f"Expected 25 provinces, found {len(provinces_data)}"
    
    expected_provinces = [
        "Phnom Penh", "Siem Reap", "Preah Sihanouk", "Kampot", "Battambang",
        "Banteay Meanchey", "Kampong Cham", "Kampong Chhnang", "Kampong Speu", "Kampong Thom",
        "Kandal", "Kep", "Koh Kong", "Kratié", "Mondulkiri",
        "Oddar Meanchey", "Pailin", "Preah Vihear", "Pursat", "Prey Veng",
        "Ratanakiri", "Stung Treng", "Svay Rieng", "Takéo", "Tboung Khmum"
    ]
    
    found_names = {p["name"] for p in provinces_data}
    for prov in expected_provinces:
        assert prov in found_names, f"Province '{prov}' missing from dataset"
        
    for p in provinces_data:
        assert "name_km" in p and p["name_km"], f"Missing name_km in {p['name']}"
        assert "capital" in p and p["capital"], f"Missing capital in {p['name']}"
        assert "description" in p and p["description"], f"Missing description in {p['name']}"
        assert "top_attractions" in p and len(p["top_attractions"]) > 0, f"Missing attractions in {p['name']}"

def test_broad_ai_intents():
    """Verify intent extraction supports coding, translation, mathematics, business, and provinces."""
    # Coding intent
    r_code = intent_service.detect_intent("Write a Python script to sort an array using quicksort.")
    assert r_code["intent"] == "coding"
    
    # Translation intent
    r_trans = intent_service.detect_intent("How to say 'Thank you very much' in Khmer?")
    assert r_trans["intent"] == "translation"
    
    # Math & science intent
    r_math = intent_service.detect_intent("Calculate the derivative of x^2 + 3x.")
    assert r_math["intent"] == "math_science"
    
    # Business & finance intent
    r_biz = intent_service.detect_intent("Explain the Bakong digital payment system in Cambodia.")
    assert r_biz["intent"] == "business_finance"
    
    # 25 Provinces extraction
    r_prov1 = intent_service.detect_intent("What are the best ecotourism places in Mondulkiri?")
    assert r_prov1["entities"].get("destination") == "Mondulkiri"
    
    r_prov2 = intent_service.detect_intent("Tell me about the marble carvings in Pursat.")
    assert r_prov2["entities"].get("destination") == "Pursat"

def test_session_rename_and_search():
    """Verify session renaming and keyword search in memory service."""
    test_sid = "test_super_ai_session_123"
    memory_service.add_message(test_sid, "user", "How to write a fast API endpoint in Python?")
    memory_service.add_message(test_sid, "assistant", "Here is how to create a fast endpoint with FastAPI...")
    
    # Rename session
    success = memory_service.rename_session(test_sid, "FastAPI Python Guide")
    assert success is True
    
    # Verify title in sessions list
    all_sessions = memory_service.get_all_sessions()
    matching = [s for s in all_sessions if s["session_id"] == test_sid]
    assert len(matching) == 1
    assert matching[0]["title"] == "FastAPI Python Guide"
    
    # Search session
    search_res = memory_service.search_sessions("FastAPI")
    assert any(s["session_id"] == test_sid for s in search_res)
    
    # Cleanup
    memory_service.delete_session(test_sid)

def test_gemini_model_setting():
    """GEMINI_MODEL from .env wins; empty falls back to the default; the chain has no repeats."""
    from app.core.config import Settings, DEFAULT_GEMINI_MODEL, DEFAULT_GEMINI_LIGHT_MODEL
    assert Settings(_env_file=None, GEMINI_MODEL="").effective_model == DEFAULT_GEMINI_MODEL
    s = Settings(_env_file=None, GEMINI_MODEL="gemini-x", GEMINI_FALLBACK_MODELS=" gemini-y, gemini-x ,,gemini-z")
    assert s.model_chain == ["gemini-x", "gemini-y", "gemini-z"]
    assert Settings(_env_file=None, GEMINI_FALLBACK_MODELS="").model_chain == [DEFAULT_GEMINI_MODEL]
    assert s.light_model_chain[0] == DEFAULT_GEMINI_LIGHT_MODEL

def test_gemini_request_shape():
    """Attachments become inlineData parts; thinkingLevel is sent only to Gemini 3+ models."""
    from app.services.gemini_service import GeminiService
    svc = GeminiService()
    body = svc._request_body(
        "gemini-3.6-flash", "What is this temple?", "sys",
        attachments=[{"type": "image/png", "data": "data:image/png;base64,AAAA"},
                     {"type": "application/pdf", "data": "BBBB"},
                     {"type": "application/zip", "data": "CCCC"}],
    )
    parts = body["contents"][0]["parts"]
    assert parts[0] == {"inlineData": {"mimeType": "image/png", "data": "AAAA"}}
    assert parts[1]["inlineData"]["mimeType"] == "application/pdf"
    assert parts[-1] == {"text": "What is this temple?"}
    assert len(parts) == 3  # unsupported zip skipped
    assert body["systemInstruction"] == {"parts": [{"text": "sys"}]}
    assert "thinkingConfig" in body["generationConfig"]
    assert "thinkingConfig" not in svc._request_body("gemini-2.5-flash", "hi", "sys", None)["generationConfig"]
    schema = {"type": "object"}
    cfg = svc._request_body("gemini-3.6-flash", "hi", "sys", None, output_schema=schema)["generationConfig"]
    assert cfg["responseMimeType"] == "application/json" and cfg["responseJsonSchema"] == schema


def _fake_gemini(handler):
    """A GeminiService whose HTTP calls go to `handler` instead of Google."""
    import httpx
    from app.services.gemini_service import GeminiService
    svc = GeminiService()
    svc._client = httpx.Client(transport=httpx.MockTransport(handler))
    return svc


def _answer(text, model):
    return {"candidates": [{"content": {"parts": [{"text": "thinking...", "thought": True}, {"text": text}]},
                            "finishReason": "STOP"}], "modelVersion": model}


def _quota_error():
    return {"error": {"code": 429, "message": "quota", "details": [
        {"@type": "type.googleapis.com/google.rpc.QuotaFailure",
         "violations": [{"quotaId": "GenerateRequestsPerDayPerProjectPerModel-FreeTier"}]}]}}


def test_gemini_falls_back_to_next_model(monkeypatch):
    """Out-of-quota and busy models are skipped; thought parts are dropped; the key goes in a header."""
    import httpx
    from app.core.config import settings
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "AQ.test-key")
    monkeypatch.setattr(settings, "GEMINI_MODEL", "m1")
    monkeypatch.setattr(settings, "GEMINI_FALLBACK_MODELS", "m2,m3")
    seen = []

    def handler(req: httpx.Request):
        assert req.headers["x-goog-api-key"] == "AQ.test-key" and "key=" not in str(req.url)
        model = req.url.path.split("/")[-1].split(":")[0]
        seen.append(model)
        if model == "m1":
            return httpx.Response(429, json=_quota_error())
        if model == "m2":
            return httpx.Response(503, json={"error": {"code": 503, "message": "high demand"}})
        return httpx.Response(200, json=_answer("Angkor Wat", "m3-001"))

    res = _fake_gemini(handler).generate_with_model("q", "sys")
    assert res == {"text": "Angkor Wat", "model": "m3-001"}
    assert seen == ["m1", "m2", "m3"]


def test_gemini_stops_on_bad_key(monkeypatch):
    """A rejected key is not retried on other models, and the user gets a notice that says why."""
    import httpx
    from app.core.config import settings
    from app.services.gemini_service import GeminiError
    from app.services.ai_router import error_message
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "bad")
    monkeypatch.setattr(settings, "GEMINI_FALLBACK_MODELS", "m2")
    calls = []

    def handler(req):
        calls.append(req)
        return httpx.Response(400, json={"error": {"code": 400, "message": "API key not valid.",
                                                   "details": [{"reason": "API_KEY_INVALID"}]}})

    try:
        _fake_gemini(handler).generate_with_model("q", "sys")
        assert False, "expected GeminiError"
    except GeminiError as e:
        assert e.reason == "invalid_key"
        assert "GEMINI_API_KEY" in error_message(e, is_km=False)
    assert len(calls) == 1


def test_gemini_stream_falls_back_then_streams(monkeypatch):
    """Streaming moves to the next model if the first fails before any text."""
    import json, httpx
    from app.core.config import settings
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "k")
    monkeypatch.setattr(settings, "GEMINI_MODEL", "m1")
    monkeypatch.setattr(settings, "GEMINI_FALLBACK_MODELS", "m2")

    def handler(req):
        if "/m1:" in req.url.path:
            return httpx.Response(429, json=_quota_error())
        assert req.url.params["alt"] == "sse"
        sse = "".join(f"data: {json.dumps(_answer(t, 'm2'))}\r\n\r\n" for t in ["សួស្តី", " Angkor"])
        return httpx.Response(200, content=sse.encode("utf-8"), headers={"content-type": "text/event-stream"})

    assert "".join(_fake_gemini(handler).generate_stream("q", "sys")) == "សួស្តី Angkor"


def test_gemini_blocked_and_missing_key(monkeypatch):
    import httpx
    from app.core.config import settings
    from app.services.gemini_service import GeminiError
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "k")
    svc = _fake_gemini(lambda req: httpx.Response(200, json={"promptFeedback": {"blockReason": "SAFETY"}}))
    try:
        svc.generate_with_model("q", "sys", models=["m1"])
        assert False, "expected GeminiError"
    except GeminiError as e:
        assert e.reason == "blocked"
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "  ")
    try:
        svc.generate_with_model("q", "sys")
        assert False, "expected GeminiError"
    except GeminiError as e:
        assert e.reason == "missing_key"


def test_api_keys_are_masked_in_logs():
    from app.core.security import security_service
    out = security_service.sanitize_sensitive_data("auth failed for AQ.Ab8RN6abcDEF_123-xyz456789012 and AIza" + "x" * 35)
    assert "abcDEF" not in out and "AQ.***REDACTED***" in out and "AIza***REDACTED***" in out

def test_api_chat_stream_and_sessions():
    """Verify streaming endpoint, session rename, and search over HTTP API."""
    from fastapi.testclient import TestClient
    from app.main import app
    
    client = TestClient(app)
    
    # Test streaming endpoint
    stream_payload = {
        "message": "Calculate 50 + 50 and explain Cambodia's capital.",
        "session_id": "test_stream_sid_888",
        "language": "en"
    }
    resp = client.post("/api/chat/stream", json=stream_payload)
    assert resp.status_code == 200
    assert "text/event-stream" in resp.headers.get("content-type", "")
    assert "data:" in resp.text
    assert "[DONE]" in resp.text
    
    # Test session rename endpoint
    rename_resp = client.patch(
        "/api/chat/sessions/test_stream_sid_888",
        json={"title": "Stream & Math Test Session"}
    )
    assert rename_resp.status_code == 200
    assert rename_resp.json()["success"] is True
    
    # Test session search endpoint
    search_resp = client.get("/api/chat/sessions/search?q=Stream")
    assert search_resp.status_code == 200
    assert search_resp.json()["success"] is True
    assert any(s["session_id"] == "test_stream_sid_888" for s in search_resp.json()["data"])
    
    # Test chat with attachments
    att_payload = {
        "message": "Here is an attached data snippet.",
        "session_id": "test_stream_sid_888",
        "attachments": [
            {
                "name": "sample.txt",
                "type": "text/plain",
                "base64": "data:text/plain;base64,SGVsbG8gQ2FtYm9kaWEgU3VwZXIgQUkh"
            }
        ]
    }
    chat_resp = client.post("/api/chat", json=att_payload)
    assert chat_resp.status_code == 200
    assert chat_resp.json()["success"] is True
    
    # Cleanup session
    memory_service.delete_session("test_stream_sid_888")

def test_storage_first_and_dynamic_outside_persistence():
    """Verify that storage/tourism is primary and dynamic knowledge persists with links only."""
    from app.core.config import settings
    from app.services.dynamic_storage_service import dynamic_storage_service
    from app.services.matching_service import matching_service

    assert "storage/tourism" in settings.DATA_DIR

    # Test saving an item with link-only pictures and websites
    sample_item = {
        "name": "Kbal Chhay Waterfall Test",
        "name_km": "ទឹកធ្លាក់ក្បាលឆាយ",
        "category": "Discovered Waterfall",
        "province": "Preah Sihanouk",
        "description": "Kbal Chhay Waterfall is a picturesque tiered cascade located north of Sihanoukville.",
        "website_links": [
            {"title": "Tourism Cambodia Guide", "url": "https://www.tourismcambodia.com/kbal-chhay"},
            {"title": "Invalid Base64", "url": "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="}
        ],
        "picture_links": [
            {"caption": "Waterfall cascade", "image_url": "https://images.example.com/kbal_chhay.jpg"}
        ],
        "tags": ["kbal chhay", "waterfall", "sihanoukville"]
    }

    saved = dynamic_storage_service.save_dynamic_item(sample_item)
    assert saved["name"] == "Kbal Chhay Waterfall Test"
    # Ensure invalid data URL was filtered out and only valid HTTP link remained
    assert len(saved["website_links"]) == 1
    assert saved["website_links"][0]["url"] == "https://www.tourismcambodia.com/kbal-chhay"
    assert len(saved["picture_links"]) == 1
    assert saved["picture_links"][0]["image_url"] == "https://images.example.com/kbal_chhay.jpg"

    # Search in storage should immediately find it
    context, sources = matching_service.build_rag_context("Tell me about Kbal Chhay Waterfall Test")
    assert len(sources) > 0
    assert any("Kbal Chhay Waterfall Test" in s["name"] for s in sources)

def test_rag_outside_search_and_auto_storage_workflow(monkeypatch):
    """Verify missing storage query triggers outside search, auto-saves to storage, and subsequent query finds it in storage."""
    import uuid
    from app.services.web_search_service import web_search_service
    from app.services.rag_service import rag_service
    from app.services.matching_service import matching_service

    test_uid = uuid.uuid4().hex[:6]
    test_place = f"Preah Nimith Cascade {test_uid}"

    mock_outside_called = {"count": 0}

    def mock_outside_search(query, max_results=4):
        mock_outside_called["count"] += 1
        return {
            "name": test_place,
            "title": test_place,
            "description": f"{test_place} is a powerful natural waterfall on the Mekong River on the Cambodia-Laos border.",
            "website_links": [{"title": "Cambodia Ecotourism", "url": "https://www.tourismcambodia.com/cascade"}],
            "picture_links": [{"caption": "Cascade Falls", "image_url": "https://upload.wikimedia.org/cascade.jpg"}],
            "tags": [test_uid, "waterfall", "mekong", "cambodia"]
        }

    monkeypatch.setattr(web_search_service, "search_outside_knowledge", mock_outside_search)

    # First query: not in baseline storage -> triggers outside search and auto-stores in storage
    res1 = rag_service.process_chat_message(
        message=f"Tell me about {test_place}",
        session_id=f"test_dynamic_storage_session_{test_uid}"
    )
    assert res1["success"] is True
    assert mock_outside_called["count"] == 1
    assert len(res1["sources"]) > 0
    assert test_place in res1["sources"][0]["name"]
    assert len(res1["sources"][0]["website_links"]) > 0
    assert res1["sources"][0]["website_links"][0]["url"].startswith("http")
    assert len(res1["sources"][0]["picture_links"]) > 0
    assert res1["sources"][0]["picture_links"][0]["image_url"].startswith("http")

    # Second query: NOW IN STORAGE -> finds directly in storage without calling outside search!
    res2 = rag_service.process_chat_message(
        message=f"Tell me about {test_place}",
        session_id=f"test_dynamic_storage_session_2_{test_uid}"
    )
    assert res2["success"] is True
    # Count should STILL be 1 because second query found it directly in storage!
    assert mock_outside_called["count"] == 1
    assert res2["is_matched"] is True
    assert any(test_place in s["name"] for s in res2["sources"])

    # Teardown: clean up dynamic knowledge storage file
    try:
        from app.services.dynamic_storage_service import dynamic_storage_service
        fpath = dynamic_storage_service.storage_filepath
        import os
        if os.path.exists(fpath):
            with open(fpath, "w", encoding="utf-8") as f:
                f.write("[]")
    except Exception:
        pass

def test_cambodia_core_knowledge_datasets():
    """Verify that all Cambodia pillar knowledge datasets are loaded into tourism_service."""
    all_items = tourism_service.get_all_items()
    item_names = {item.get("name") for item in all_items}

    # Business dataset
    assert "Cambodia Business Registration via CamDX Single Portal" in item_names
    assert "Cambodian Corporate & Small Business Tax System" in item_names

    # Government dataset
    assert "Cambodian Passport Application & Renewal (GDI)" in item_names
    assert "Cambodia Visas & Official E-Visa Portal" in item_names
    assert "Cambodian Driver's License Issuance & Foreign Conversion (MPWT)" in item_names

    # Education dataset
    assert "Cambodian National High School Exam (BacII / បាក់ឌុប)" in item_names
    assert "Leading Cambodian Universities & Higher Education" in item_names

    # Technology dataset
    assert "Bakong KHQR API & Developer Integration" in item_names

    # Language dataset
    assert "Standard Khmer Official & Business Letter Structure" in item_names
    assert "Khmer Orthography, Unicode Rules & Diacritical Marks" in item_names

    # Culture dataset additions
    assert "Kun Bokator (Traditional Khmer Martial Art)" in item_names
    assert "Chronology of Cambodian History & The Khmer Empire" in item_names

def test_cambodia_pillar_matching_and_disclaimers():
    """Verify that RAG matching retrieves official portals and documents for government and business queries."""
    from app.services.matching_service import matching_service

    # Test CamDX business retrieval
    ctx_biz, sources_biz = matching_service.build_rag_context("How do I register a company through CamDX in Cambodia?")
    assert len(sources_biz) > 0
    assert any("CamDX" in s["name"] for s in sources_biz)
    assert "registrationservices.gov.kh" in ctx_biz

    # Test GDI passport retrieval
    ctx_gov, sources_gov = matching_service.build_rag_context("What documents are required for a Cambodian passport at GDI?")
    assert len(sources_gov) > 0
    assert any("Passport" in s["name"] for s in sources_gov)
    assert "gdi.gov.kh" in ctx_gov
    assert "ID Card" in ctx_gov or "សំបុត្រកំណើត" in ctx_gov

def test_cambodia_intents_detection():
    """Verify intent extraction detects government, education, language, and tech queries."""
    # Government query
    r_gov = intent_service.detect_intent("Where can I renew my Cambodian passport?")
    assert r_gov["intent"] == "cambodia_government"

    # Education query
    r_edu = intent_service.detect_intent("What subjects are on the Grade 12 BacII exam in Cambodia?")
    assert r_edu["intent"] == "cambodia_education"

    # Language query
    r_lang = intent_service.detect_intent("How do I format a formal administrative letter in Khmer?")
    assert r_lang["intent"] == "khmer_language"

    # Tech query
    r_tech = intent_service.detect_intent("How to integrate Bakong KHQR in a Laravel Vue application?")
    assert r_tech["intent"] in ["cambodia_tech", "coding"]


def test_smart_context_aware_suggestions_tourism_progression():
    """Verify context-aware suggestion progression for Cambodia tourism (Siem Reap -> Angkor Wat)."""
    from app.services.suggestion_service import suggestion_service

    # Step 1: User asks to plan a trip to Siem Reap
    res1 = suggestion_service.generate_context_suggestions(
        message="Plan a trip to Siem Reap",
        answer="Siem Reap is home to the majestic Angkor Archaeological Park...",
        language="en"
    )
    assert len(res1["suggestions"]) == 4
    assert "Angkor" in res1["topic"] or "Siem Reap" in res1["topic"]
    # Should recommend itineraries, transportation, costs, temples
    joined1 = " ".join(res1["suggestions"]).lower()
    assert any(w in joined1 for w in ["itinerary", "day", "transportation", "cost", "budget", "angkor", "temple"])

    # Step 2: Next user question specifically about Angkor Wat
    res2 = suggestion_service.generate_context_suggestions(
        message="Tell me about Angkor Wat temple and tickets",
        answer="Angkor Wat was built in the 12th century by King Suryavarman II. Passes are $37 for 1 day...",
        language="en",
        history=[
            {"role": "user", "content": "Plan a trip to Siem Reap"},
            {"role": "assistant", "content": "Siem Reap is home to the majestic Angkor Archaeological Park..."}
        ]
    )
    assert len(res2["suggestions"]) == 4
    joined2 = " ".join(res2["suggestions"]).lower()
    assert any(w in joined2 for w in ["history", "ticket", "pass", "sunrise", "nearby", "temple"])

def test_smart_context_aware_suggestions_islands_and_coastal_progression():
    """Verify context-aware suggestion progression for Cambodian coastal destinations (Koh Rong -> Kampot & Kep)."""
    from app.services.suggestion_service import suggestion_service

    # Step 1: User asks about Koh Rong beach vacation
    res1 = suggestion_service.generate_context_suggestions(
        message="What are the best beaches on Koh Rong island?",
        answer="Koh Rong is famous for its white sand beaches, turquoise waters, and vibrant island life...",
        language="en"
    )
    assert len(res1["suggestions"]) == 4
    assert "Coastal" in res1["topic"] or "Beach" in res1["topic"] or "ឆ្នេរ" in res1["topic"]
    joined1 = " ".join(res1["suggestions"]).lower()
    assert any(w in joined1 for w in ["ferry", "beach", "crab", "pepper", "bokor", "island", "sanloem"])

    # Step 2: Follow-up on Kampot and Kep
    res2 = suggestion_service.generate_context_suggestions(
        message="Tell me about fresh crab and pepper in Kampot and Kep",
        answer="Kep is world-famous for its Crab Market where fresh blue swimmer crabs are cooked with green Kampot pepper...",
        language="en",
        history=[
            {"role": "user", "content": "What are the best beaches on Koh Rong island?"},
            {"role": "assistant", "content": "Koh Rong is famous for its white sand beaches..."}
        ]
    )
    assert len(res2["suggestions"]) == 4
    joined2 = " ".join(res2["suggestions"]).lower()
    assert any(w in joined2 for w in ["crab", "pepper", "bokor", "ferry", "island", "market"])

def test_smart_context_aware_suggestions_food_and_nature_progression():
    """Verify context-aware suggestions for authentic Khmer cuisine and eco-tourism."""
    from app.services.suggestion_service import suggestion_service

    # Step 1: Authentic Khmer food
    res1 = suggestion_service.generate_context_suggestions(
        message="What authentic Khmer dishes should I try in Cambodia?",
        answer="Must-try traditional Cambodian dishes include Fish Amok steamed in banana leaves, Beef Lok Lak...",
        language="en"
    )
    assert len(res1["suggestions"]) == 4
    joined1 = " ".join(res1["suggestions"]).lower()
    assert any(w in joined1 for w in ["amok", "lok lak", "noodles", "market", "cooking", "curry"])

    # Step 2: Eco-tourism in Mondulkiri
    res2 = suggestion_service.generate_context_suggestions(
        message="Tell me about Bousra waterfall and elephant sanctuaries in Mondulkiri",
        answer="Mondulkiri is an eco-tourism hub with the double-drop Bousra Waterfall and community elephant sanctuaries...",
        language="en",
        history=[
            {"role": "user", "content": "What authentic Khmer dishes should I try in Cambodia?"}
        ]
    )
    assert len(res2["suggestions"]) == 4
    joined2 = " ".join(res2["suggestions"]).lower()
    assert any(w in joined2 for w in ["bousra", "waterfall", "elephant", "yeak laom", "lake", "nature"])

def test_smart_context_aware_suggestions_khmer_language():
    """Verify natural Khmer suggestions when user is communicating in Khmer."""
    from app.services.suggestion_service import suggestion_service

    res_km = suggestion_service.generate_context_suggestions(
        message="តើការចុះបញ្ជីអាជីវកម្មតាម CamDX ត្រូវធ្វើដូចម្តេច?",
        answer="ការចុះបញ្ជីអាជីវកម្មតាមថ្នាល CamDX ត្រូវឆ្លងកាត់ក្រសួងពាណិជ្ជកម្ម អគ្គនាយកដ្ឋានពន្ធដារ និងក្រសួងការងារ...",
        language="km"
    )
    assert len(res_km["suggestions"]) == 4
    # Check that all suggestions are in Khmer
    for sugg in res_km["suggestions"]:
        assert any('\u1780' <= char <= '\u17FF' for char in sugg), f"Suggestion '{sugg}' should contain Khmer text"

def test_suggestion_refresh_and_alternative_variation():
    """Verify that requesting refresh with excluded suggestions returns alternative items."""
    from app.services.suggestion_service import suggestion_service

    # First round
    res1 = suggestion_service.generate_context_suggestions(
        message="Siem Reap tourism attractions",
        language="en"
    )
    first_suggestions = res1["suggestions"]

    # Second round with refresh=True and excluding first suggestions
    res2 = suggestion_service.generate_context_suggestions(
        message="Siem Reap tourism attractions",
        language="en",
        refresh=True,
        exclude=first_suggestions
    )
    second_suggestions = res2["suggestions"]
    assert len(second_suggestions) == 4
    # Should have different suggestions
    overlap = set(first_suggestions).intersection(set(second_suggestions))
    assert len(overlap) < len(first_suggestions), "Refresh should introduce alternative suggestions"

def test_chat_suggestions_api_endpoint():
    """Verify POST /api/chat/suggestions endpoint returns validated 4-item structured JSON."""
    from fastapi.testclient import TestClient
    from app.main import app

    client = TestClient(app)
    payload = {
        "message": "What is the capital of Cambodia and top places to see?",
        "answer": "Phnom Penh is the capital of Cambodia. Top places include the Royal Palace, National Museum...",
        "language": "en"
    }

    resp = client.post("/api/chat/suggestions", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert data["success"] is True
    assert "topic" in data and len(data["topic"]) > 0
    assert "suggestions" in data
    assert len(data["suggestions"]) == 4
    for item in data["suggestions"]:
        assert isinstance(item, str) and len(item.strip()) > 0

def test_chat_uses_fake_gemini_not_real_api():
    """conftest.py routes Gemini to a local fake: chat answers come from it, in the user's language."""
    from fastapi.testclient import TestClient
    from app.main import app
    from tests.conftest import FAKE_ANSWER_EN, FAKE_ANSWER_KM
    client = TestClient(app)
    en = client.post("/api/chat", json={"message": "Write a short poem about the Mekong river", "language": "en"}).json()
    assert FAKE_ANSWER_EN in en["data"]["answer"]
    km = client.post("/api/chat/stream", json={"message": "សូមសរសេរកំណាព្យខ្លីអំពីទន្លេមេគង្គ", "language": "km"})
    assert "ចម្លើយសាកល្បង" in km.text

def test_gemini_json_shares_one_time_budget(monkeypatch):
    """Suggestions get one total time budget: each model waits only for what's left."""
    import json, httpx
    from app.core.config import settings
    from app.services import gemini_service as gs
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "k")
    monkeypatch.setattr(settings, "GEMINI_LIGHT_MODEL", "slow")
    monkeypatch.setattr(settings, "GEMINI_MODEL", "fast")
    clock = {"now": 100.0}
    monkeypatch.setattr(gs.time, "monotonic", lambda: clock["now"])
    seen = []

    def handler(req):
        model = req.url.path.split("/")[-1].split(":")[0]
        seen.append((model, req.extensions["timeout"]["read"]))
        if model == "slow":
            clock["now"] += 4.0  # hangs for 4 of the 6 seconds
            raise httpx.ReadTimeout("timed out", request=req)
        return httpx.Response(200, json=_answer(json.dumps({"topic": "t", "suggestions": ["a"]}), "fast"))

    assert _fake_gemini(handler).generate_json("q", "sys", {"type": "object"}) == {"topic": "t", "suggestions": ["a"]}
    assert seen == [("slow", gs.JSON_TIME_BUDGET_SECONDS), ("fast", gs.JSON_TIME_BUDGET_SECONDS - 4.0)]


def test_gemini_json_stops_when_budget_is_spent(monkeypatch):
    """Once the budget is gone, no more models are tried and the caller's fallback is used."""
    import httpx
    from app.core.config import settings
    from app.services import gemini_service as gs
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "k")
    clock = {"now": 0.0}
    monkeypatch.setattr(gs.time, "monotonic", lambda: clock["now"])
    calls = []

    def handler(req):
        calls.append(req)
        clock["now"] += gs.JSON_TIME_BUDGET_SECONDS  # first model eats the whole budget
        raise httpx.ReadTimeout("timed out", request=req)

    assert _fake_gemini(handler).generate_json("q", "sys", {"type": "object"}) is None
    assert len(calls) == 1
