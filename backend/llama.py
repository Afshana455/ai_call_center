import httpx
import json
import asyncio

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL_NAME = "llama3.2:3b"

DEFAULT_RESPONSE = {
    "intent": "general",
    "sentiment": "calm",
    "escalation_risk": "low",
    "compliance_flag": None,
    "suggested_replies": [
        "I understand your concern. Let me check that for you.",
        "Thank you for bringing this to my attention.",
        "I will resolve this for you right away."
    ]
}


def build_prompt(conversation_history: list, rag_result: str) -> str:
    # Only use last 6 turns to keep prompt short and fast
    recent = conversation_history[-4:] if len(conversation_history) > 4 else conversation_history

    convo_text = "\n".join([
        f"{turn['speaker']}: {turn['text']}"
        for turn in recent
    ])

    rag_section = f"\nRelevant policy:\n{rag_result}" if rag_result else ""

    return f"""You are an AI copilot for a telecom call center agent. Analyse the conversation and return a JSON response.

Conversation so far:
{convo_text}
{rag_section}

Rules:
- intent must be exactly one of: network_outage, billing, plan, technical, general
- sentiment must be exactly one of: calm, upset, angry, escalating
- escalation_risk must be exactly one of: low, medium, high
- compliance_flag must be null OR a short warning string if agent said something wrong
- If the agent said anything about guaranteeing 100 percent uptime, set compliance_flag to: WARNING - Never guarantee 100 percent uptime. SLA is 99.5 percent only.
- suggested_replies must be a list of exactly 3 short professional reply strings for the agent to say next

Return ONLY this JSON with no other text before or after it:
{{
  "intent": "network_outage",
  "sentiment": "calm",
  "escalation_risk": "low",
  "compliance_flag": null,
  "suggested_replies": ["reply1", "reply2", "reply3"]
}}"""


async def call_llama(prompt: str) -> dict:
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            response = await client.post(
                OLLAMA_URL,
                json={
                    "model": MODEL_NAME,
                    "prompt": prompt,
                    "stream": False,
                    "options": {
                        "temperature": 0.3,
                        "num_predict": 300
                    }
                }
            )
            raw_text = response.json().get("response", "")
            return parse_response(raw_text)

    except httpx.TimeoutException:
        print("LLaMA timeout — using default response")
        return DEFAULT_RESPONSE
    except Exception as e:
        print(f"LLaMA error: {e}")
        return DEFAULT_RESPONSE


def parse_response(text: str) -> dict:
    try:
        # Find JSON between first { and last }
        start = text.find("{")
        end   = text.rfind("}") + 1
        if start == -1 or end == 0:
            return DEFAULT_RESPONSE

        json_str = text[start:end]
        parsed   = json.loads(json_str)

        # Validate all required fields exist
        required = ["intent", "sentiment", "escalation_risk",
                    "compliance_flag", "suggested_replies"]
        for field in required:
            if field not in parsed:
                parsed[field] = DEFAULT_RESPONSE[field]

        # Ensure suggested_replies has exactly 3 items
        if not isinstance(parsed["suggested_replies"], list):
            parsed["suggested_replies"] = DEFAULT_RESPONSE["suggested_replies"]
        while len(parsed["suggested_replies"]) < 3:
            parsed["suggested_replies"].append("Thank you for your patience.")

        return parsed

    except json.JSONDecodeError:
        print(f"JSON parse failed on: {text[:100]}")
        return DEFAULT_RESPONSE


async def generate_summary(conversation_history: list) -> str:
    if not conversation_history:
        return "No conversation recorded."

    convo_text = "\n".join([
        f"{turn['speaker']}: {turn['text']}"
        for turn in conversation_history
    ])

    prompt = f"""A telecom customer service call just ended. Here is the full conversation:

{convo_text}

Write a structured post-call summary in under 100 words covering:
- Issue type
- What the customer reported
- How the agent responded
- Resolution given
- Whether follow-up is needed

Write it as plain text, no bullet points, no JSON."""

    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            response = await client.post(
                OLLAMA_URL,
                json={
                    "model": MODEL_NAME,
                    "prompt": prompt,
                    "stream": False,
                    "options": {"temperature": 0.3, "num_predict": 200}
                }
            )
            return response.json().get("response", "Summary unavailable.")
    except Exception as e:
        print(f"Summary generation error: {e}")
        return "Summary could not be generated."