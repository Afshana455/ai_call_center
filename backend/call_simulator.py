import asyncio
import json
import os

# ── Paths ─────────────────────────────────────────────────────
DEMO_WAV_PATH        = os.path.join(os.path.dirname(__file__), "../data/demo_call.wav")
DEMO_TRANSCRIPT_PATH = os.path.join(os.path.dirname(__file__), "../data/demo_call_transcript.json")

# Shared conversation history — reset at start of each call
conversation_history = []


def reset_conversation():
    global conversation_history
    conversation_history = []


def load_transcript(json_path: str) -> list:
    """Load the transcript JSON saved by generate_audio.py."""
    if not os.path.exists(json_path):
        print(f"Transcript file not found: {json_path}")
        print("Run generate_audio.py first.")
        return []
    with open(json_path, encoding="utf-8") as f:
        return json.load(f)


async def stream_audio():
    """
    Streams the demo call transcript line by line with realistic timing.

    Instead of running Whisper on audio (which caused mid-sentence cuts),
    we read the transcript JSON that was saved during audio generation.
    Each line is the complete sentence exactly as recorded — no splitting.

    Yields: (customer_text, agent_text, language)
    - Only one of customer_text / agent_text is non-empty per yield.
    - language is always "en" (extend here for multilingual demos).
    """
    global conversation_history

    transcript = load_transcript(DEMO_TRANSCRIPT_PATH)
    if not transcript:
        return

    print(f"Demo transcript loaded — {len(transcript)} lines")

    # Delay between each line (seconds) — adjust to control demo speed
    # 3.5 seconds gives LLaMA enough time to respond before next line
    LINE_DELAY = 3.5

    for i, entry in enumerate(transcript):
        speaker = entry["speaker"]
        text    = entry["text"]

        # Add to shared conversation history
        conversation_history.append({"speaker": speaker, "text": text})

        # Yield in the format main.py expects
        if speaker == "CUSTOMER":
            customer_text = text
            agent_text    = ""
        else:
            customer_text = ""
            agent_text    = text

        print(f"[{i+1}/{len(transcript)}] {speaker}: {text[:70]}...")
        yield customer_text, agent_text, "en"

        # Wait before streaming next line
        # Last line gets no wait — call ends immediately after
        if i < len(transcript) - 1:
            await asyncio.sleep(LINE_DELAY)