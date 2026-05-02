import asyncio
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from database import (
    init_db, get_caller_history, get_caller_transcript_context,
    save_call, update_call, save_transcript_line,
    log_suggestion, mark_suggestion_used, get_audit_log
)
from knowledge_base import load_kb, search
from llama import call_llama, build_prompt, generate_summary
from call_simulator import reset_conversation, stream_audio

app = FastAPI(title="NovaSense AI Copilot", version="5.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

LANGUAGE_NAMES = {
    "en": "English", "ta": "Tamil", "hi": "Hindi",
    "te": "Telugu",  "ml": "Malayalam", "kn": "Kannada",
    "mr": "Marathi", "bn": "Bengali",   "gu": "Gujarati"
}


DEMO_PHONE = "9876543210"


@app.on_event("startup")
async def startup():
    print("Starting NovaSense backend...")
    init_db()
    load_kb()
    from knowledge_base import collection
    print(f"Knowledge base: {collection.count()} chunks loaded")
    print("Backend ready.")


@app.get("/health")
async def health():
    return JSONResponse({"status": "ok", "message": "NovaSense is running"})


@app.get("/call-start/{phone}")
async def call_start(phone: str):
    history    = get_caller_history(phone)
    unresolved = sum(1 for h in history if not h["resolved"])
    churn_risk = round((unresolved / len(history)) * 100) if history else 0
    return {
        "phone":       phone,
        "total_calls": len(history),
        "history":     history,
        "is_repeat":   len(history) > 0,
        "churn_risk":  churn_risk
    }


@app.get("/kb/search")
async def search_kb(q: str):
    return JSONResponse({"query": q, "result": search(q, n_results=2)})


class SuggestionUsed(BaseModel):
    suggestion_id: int

@app.post("/suggestion-used")
async def suggestion_used(data: SuggestionUsed):
    mark_suggestion_used(data.suggestion_id)
    return {"status": "logged"}


@app.get("/audit/{call_id}")
async def audit_log(call_id: int):
    log        = get_audit_log(call_id)
    used_count = sum(1 for e in log if e["used"])
    return {
        "call_id":           call_id,
        "total_suggestions": len(log),
        "suggestions_used":  used_count,
        "log":               log
    }


@app.websocket("/ws/call")
async def websocket_call(ws: WebSocket):
    await ws.accept()
    reset_conversation()

    call_id     = None
    last_result = {}
    phone       = DEMO_PHONE
    prev_lang   = "en"

    try:
        # Step 1 — Load and send full caller context
        history    = get_caller_history(phone)
        unresolved = sum(1 for h in history if not h["resolved"])
        churn_risk = round((unresolved / len(history)) * 100) if history else 0

        # Get rich context from past transcripts (not just summaries)
        past_context = get_caller_transcript_context(phone, last_n_calls=2)

        await ws.send_json({
            "event":        "customer_loaded",
            "phone":        phone,
            "total_calls":  len(history),
            "history":      history,
            "is_repeat":    len(history) > 0,
            "churn_risk":   churn_risk,
            "past_context": past_context[:200] if past_context else ""
        })

        # Step 2 — Create call record
        call_id = save_call(phone, "unknown", "Call in progress", False)

        # Step 3 — Stream live demo call
        async for customer_text, agent_text, detected_lang in stream_audio():

            from call_simulator import conversation_history

            query = customer_text if customer_text else agent_text
            if not query:
                continue

            transcript_line = f"CUSTOMER: {customer_text}" if customer_text else f"AGENT: {agent_text}"
            speaker         = "CUSTOMER" if customer_text else "AGENT"

            # Save each line to transcripts table in real time
            save_transcript_line(call_id, phone, speaker, query)

            # Language detection
            lang_alert = None
            if detected_lang != "en" and detected_lang != prev_lang:
                lang_name  = LANGUAGE_NAMES.get(detected_lang, detected_lang.upper())
                lang_alert = f"Language detected: {lang_name} — customer may have switched languages"
                prev_lang  = detected_lang

            # Build prompt — inject past transcript context for richer AI memory
            kb_result    = search(query, n_results=1)
            history_ctx  = get_caller_history(phone)
            prompt       = build_prompt_with_context(conversation_history, kb_result, history_ctx, past_context)
            result       = await call_llama(prompt)

            # Compliance safety net
            if agent_text:
                al = agent_text.lower()
                if ("guarantee" in al and "uptime" in al) or "100 percent uptime" in al or "100% uptime" in al:
                    result["compliance_flag"] = "WARNING — Never guarantee 100% uptime. SLA is 99.5% only. Legal liability."
                elif "cannot help" in al or "can't help" in al:
                    result["compliance_flag"] = "WARNING — Never say cannot help. Say: let me find the best way to help you."

            last_result = result

            # Log suggestions
            suggestion_ids = []
            if call_id and result.get("suggested_replies"):
                for s in result["suggested_replies"]:
                    sid = log_suggestion(call_id, s)
                    suggestion_ids.append(sid)

            await ws.send_json({
                "event":          "transcript_line",
                "transcript":     transcript_line,
                "speaker":        speaker,
                "text":           query,
                "sentiment":      result.get("sentiment", "calm"),
                "intent":         result.get("intent", "general"),
                "knowledge":      kb_result,
                "suggestions":    result.get("suggested_replies", []),
                "suggestion_ids": suggestion_ids,
                "compliance":     result.get("compliance_flag"),
                "escalation":     result.get("escalation_risk", "low"),
                "call_id":        call_id,
                "language":       detected_lang if detected_lang != "en" else None,
                "lang_alert":     lang_alert
            })

        # Step 4 — Generate summary and update record
        from call_simulator import conversation_history as final_history
        summary = await generate_summary(final_history)
        update_call(call_id, last_result.get("intent", "unknown"), summary, True)

        audit = get_audit_log(call_id)
        used  = sum(1 for e in audit if e["used"])

        await ws.send_json({
            "event":             "call_ended",
            "summary":           summary,
            "call_id":           call_id,
            "audit_log":         audit,
            "suggestions_used":  used,
            "total_suggestions": len(audit)
        })

    except WebSocketDisconnect:
        print(f"Client disconnected. Call ID: {call_id}")
    except Exception as e:
        import traceback
        traceback.print_exc()
        try:
            await ws.send_json({"event": "error", "message": str(e)})
        except Exception:
            pass


def build_prompt_with_context(
    conversation_history: list,
    kb_result: str,
    call_history: list,
    past_transcript_context: str
) -> str:
    """
    Enhanced prompt builder that injects:
    1. Past call summaries from call_history table
    2. Actual transcript lines from past calls
    3. Current conversation
    4. Relevant KB policy
    """
    from llama import build_prompt

    # Build history summary section
    history_section = ""
    if call_history:
        lines = []
        for h in call_history[:3]:
            status = "resolved" if h["resolved"] else "unresolved"
            lines.append(f"- {h['time'][:10]}: {h['issue']} ({status}) — {h['summary'][:100]}")
        history_section = "CUSTOMER CALL HISTORY:\n" + "\n".join(lines)

    # Build past transcript section
    transcript_section = ""
    if past_transcript_context:
        transcript_section = f"\nRECENT PAST CONVERSATION CONTEXT:\n{past_transcript_context[:400]}"

    # Inject into the standard prompt
    recent = conversation_history[-4:]
    convo_text = "\n".join(f"{t['speaker']}: {t['text']}" for t in recent)
    rag_section = f"\nRelevant policy:\n{kb_result}" if kb_result else ""

    return f"""You are an AI copilot for a telecom call center agent. Analyse the conversation and return a JSON response.

{history_section}
{transcript_section}

Current conversation:
{convo_text}
{rag_section}

Rules:
- intent must be exactly one of: network_outage, billing, plan, technical, general
- sentiment must be exactly one of: calm, upset, angry, escalating
- escalation_risk must be exactly one of: low, medium, high
- compliance_flag must be null OR a short warning string if agent said something wrong
- If the agent said anything about guaranteeing 100 percent uptime, set compliance_flag to: WARNING - Never guarantee 100 percent uptime. SLA is 99.5 percent only.
- suggested_replies must be a list of exactly 3 short professional reply strings for the agent to say next
- Use the customer call history above to make suggestions more relevant to their specific situation

Return ONLY this JSON with no other text before or after it:
{{
  "intent": "billing",
  "sentiment": "calm",
  "escalation_risk": "low",
  "compliance_flag": null,
  "suggested_replies": ["reply1", "reply2", "reply3"]
}}"""