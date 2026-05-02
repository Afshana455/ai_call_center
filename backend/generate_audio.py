import pyttsx3
import numpy as np
import soundfile as sf
import os
import json
import tempfile

SAMPLE_RATE   = 22050
PAUSE_SAMPLES = int(SAMPLE_RATE * 1.5)

RECORDINGS = {

    "9876543210": [
        {
            "filename": "call_9876543210_1.wav",
            "timestamp": "2026-03-10 09:00:00",
            "customer": [
                "Hello, my internet has been completely down since this morning. I work from home and this is very urgent.",
                "My pincode is 641001. The outage has been going on for about 5 hours now.",
                "Okay thank you. Please make sure it gets resolved quickly.",
            ],
            "agent": [
                "Good morning, I am sorry to hear that. Let me check the outage status for your area right away.",
                "I can confirm there is a known outage in your area. Our team is working on it and the expected fix is by 6pm today.",
                "Absolutely, I am logging this complaint with reference number OUT20260310. You will get an SMS update.",
            ]
        },
        {
            "filename": "call_9876543210_2.wav",
            "timestamp": "2026-03-15 14:00:00",
            "customer": [
                "Hello, my internet is still having issues. It keeps dropping every few hours. This is the second time I am calling.",
                "I already tried restarting the device. The issue keeps coming back.",
                "This is really affecting my work. I need this fixed permanently.",
            ],
            "agent": [
                "I understand your frustration and I sincerely apologise for the repeated inconvenience.",
                "I can see your previous complaint from March 10th. Let me escalate this to our field team for a permanent fix.",
                "I am raising a high priority ticket now. Reference number TECH20260315. Our team will visit within 24 hours.",
            ]
        },
        {
            "filename": "call_9876543210_3.wav",
            "timestamp": "2026-03-18 11:00:00",
            "customer": [
                "Hi, I was charged twice for my Standard 2GB data pack this month. I can see two transactions of Rs.299 on the same day.",
                "The two charges are on March 17th at 10am and 2pm. I only recharged once.",
                "I need the extra Rs.299 refunded immediately. This is a mistake on your side.",
            ],
            "agent": [
                "I am sorry for this billing error. Let me check your account right now.",
                "I can confirm there are two charges on March 17th. The second one is clearly a system error. I am initiating a full refund of Rs.299.",
                "Your refund reference number is REF20260318. The amount will be credited within 3 to 5 business days. I apologise for the inconvenience.",
            ]
        },
    ],

    "8765432109": [
        {
            "filename": "call_8765432109_1.wav",
            "timestamp": "2026-03-12 10:00:00",
            "customer": [
                "My internet speed has been very slow for the past two days. Pages are taking forever to load.",
                "I already tried restarting my phone but it did not help. The speed is extremely slow.",
                "Thank you, I will try those steps.",
            ],
            "agent": [
                "I am sorry to hear that. Let me run through some troubleshooting steps with you.",
                "Please try toggling airplane mode on and off. Also check if your daily data limit of 2GB has been used up. After the limit speed reduces to 64kbps.",
                "If the issue continues please call us back and we will raise a network quality ticket for your area.",
            ]
        },
        {
            "filename": "call_8765432109_2.wav",
            "timestamp": "2026-03-19 16:00:00",
            "customer": [
                "I want to upgrade from the Standard 2GB plan to the Premium 3GB plan. Can you help me with that?",
                "Does the upgrade happen immediately? And what about my remaining data from this month?",
                "Okay that sounds good. Please go ahead with the upgrade.",
            ],
            "agent": [
                "Of course, I can help you upgrade your plan right away.",
                "The Premium plan at Rs.599 gives you 3GB per day for 84 days with free national roaming. The upgrade activates within 15 minutes.",
                "Your plan has been upgraded successfully. You will receive an SMS confirmation shortly. Is there anything else I can help you with?",
            ]
        },
    ],

    "7654321098": [
        {
            "filename": "call_7654321098_1.wav",
            "timestamp": "2026-03-11 08:30:00",
            "customer": [
                "I recharged my number for Rs.299 last night but my plan was not activated. The money was deducted from my account.",
                "My UPI transaction ID is UPI20260310001. I can confirm the money left my account.",
                "Please activate my plan as soon as possible. I have been without data since last night.",
            ],
            "agent": [
                "I am really sorry about this. Failed recharges are very rare but I will resolve this for you immediately.",
                "I can see the transaction was received on our end but the activation failed due to a system error. I am manually activating your Standard plan right now.",
                "Your plan is now active. I have also added 1 day free data credit as compensation for the inconvenience. The reference is BILL20260311.",
            ]
        },
        {
            "filename": "call_7654321098_2.wav",
            "timestamp": "2026-03-16 12:00:00",
            "customer": [
                "My SIM is showing no network signal at all since this morning. I cannot make calls or use data.",
                "I have tried removing the SIM and reinserting it. Still no signal.",
                "Okay I will try that. What if it still does not work?",
            ],
            "agent": [
                "I understand, let me check if there are any issues with your SIM or network in your area.",
                "I can see your SIM is active. Please try removing the SIM, cleaning it gently with a dry cloth, reinserting it and restarting the phone.",
                "If it still does not work, please visit any NovaTel store with your ID proof and we will replace the SIM at no charge within 30 minutes.",
            ]
        },
    ],

    "6543210987": [
        {
            "filename": "call_6543210987_1.wav",
            "timestamp": "2026-03-13 15:00:00",
            "customer": [
                "My bill this month seems much higher than usual. I am on the Standard plan but the charges look wrong.",
                "I see a charge of Rs.299 for the plan and also Rs.51 for a data add-on. I did not purchase any add-on.",
                "Can you remove that add-on charge and refund me?",
            ],
            "agent": [
                "Let me look into your account right away.",
                "I can see the Rs.51 data add-on was activated on March 8th. Our records show it was ordered from your number. Do you recall activating it?",
                "I understand. I will raise a dispute for this charge. The investigation will take 24 hours and if confirmed as an error we will refund Rs.51 to your account.",
            ]
        },
        {
            "filename": "call_6543210987_2.wav",
            "timestamp": "2026-03-19 17:00:00",
            "customer": [
                "I am very unhappy with NovaTel service. The network quality is poor and billing issues keep happening. I am seriously thinking of switching to Airtel.",
                "I have been a customer for 2 years and the service just keeps getting worse.",
                "What can you offer me to stay? Otherwise I will switch.",
            ],
            "agent": [
                "I completely understand your frustration and I sincerely apologise for the experience you have had.",
                "I value your loyalty as a 2-year customer. I would like to offer you our special retention pack of 7 days free data at absolutely no cost.",
                "I am applying the retention pack to your account right now. I am also escalating your feedback to our senior team. Please give us a chance to improve your experience.",
            ]
        },
    ],

}

DEMO_CALL = {
    "customer": [
        "Hello, my name is Priya. I have been charged twice for my data pack again this month. This keeps happening every month.",
        "This is the third time I am calling about a billing issue. Last time you gave me a refund but the problem never gets fixed permanently.",
        "I want compensation. I am paying full amount and getting these errors repeatedly. I am thinking of switching to Jio.",
        "When will my internet actually be restored? I also had a network outage last week.",
        "Okay fine. If you fix it properly this time I will stay. What reference number should I note down?",
    ],
    "agent": [
        "Good morning, my name is Ravi. I am so sorry to hear that Priya. Let me pull up your account right away.",
        "I can see your history here. I completely understand your frustration. This should not keep happening.",
        "I want to assure you Priya, we guarantee 100 percent uptime on all our plans and your money will definitely come back.",
        "I can see the duplicate charge right now. I am initiating a full refund of Rs.299 immediately and flagging your account for a permanent fix.",
        "Your refund reference number is REF20260320. Amount Rs.299. Processing in 3 to 5 business days. I am also adding 3 days free data to your account as goodwill.",
    ]
}


def text_to_audio(text: str, rate: int = 150) -> np.ndarray:
    engine = pyttsx3.init()
    engine.setProperty("rate", rate)
    tmp = tempfile.mktemp(suffix=".wav")
    engine.save_to_file(text, tmp)
    engine.runAndWait()
    if os.path.exists(tmp):
        audio, _ = sf.read(tmp)
        os.remove(tmp)
        if audio.ndim > 1:
            audio = audio[:, 0]
        return audio.astype(np.float32)
    return np.zeros(PAUSE_SAMPLES, dtype=np.float32)


def build_call(customer_lines: list, agent_lines: list) -> tuple:
    """
    Build a mono audio array and a transcript list simultaneously.

    The audio is mono — all speech in one channel.
    The transcript JSON records exactly what each speaker said.
    call_simulator.py reads the JSON directly, so Whisper is never needed.

    Returns:
        audio   : np.ndarray  (mono float32)
        transcript : list of {"speaker": str, "text": str, "delay": float}
    """
    max_lines  = max(len(customer_lines), len(agent_lines))
    frames     = []
    transcript = []
    turn_pause = np.zeros(int(SAMPLE_RATE * 1.5), dtype=np.float32)
    short_gap  = np.zeros(int(SAMPLE_RATE * 0.4), dtype=np.float32)

    current_time = 0.0

    for i in range(max_lines):

        # Customer speaks
        if i < len(customer_lines):
            cust_audio = text_to_audio(customer_lines[i], rate=140)
            transcript.append({
                "speaker": "CUSTOMER",
                "text":    customer_lines[i],
                "delay":   round(current_time, 2)
            })
            frames.append(cust_audio)
            current_time += len(cust_audio) / SAMPLE_RATE
        frames.append(short_gap)
        current_time += len(short_gap) / SAMPLE_RATE

        # Agent responds
        if i < len(agent_lines):
            agent_audio = text_to_audio(agent_lines[i], rate=160)
            transcript.append({
                "speaker": "AGENT",
                "text":    agent_lines[i],
                "delay":   round(current_time, 2)
            })
            frames.append(agent_audio)
            current_time += len(agent_audio) / SAMPLE_RATE
        frames.append(turn_pause)
        current_time += len(turn_pause) / SAMPLE_RATE

    audio = np.concatenate(frames)
    return audio, transcript


def save_call_files(audio: np.ndarray, transcript: list, wav_path: str):
    """Save the WAV file and the matching transcript JSON side by side."""
    os.makedirs(os.path.dirname(wav_path), exist_ok=True)

    # Save audio
    sf.write(wav_path, audio, SAMPLE_RATE)

    # Save transcript JSON with same base name
    json_path = wav_path.replace(".wav", "_transcript.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(transcript, f, indent=2, ensure_ascii=False)

    duration = len(audio) / SAMPLE_RATE
    print(f"  WAV:        {wav_path} ({duration:.1f}s)")
    print(f"  Transcript: {json_path} ({len(transcript)} lines)")


if __name__ == "__main__":
    BASE           = os.path.dirname(__file__)
    RECORDINGS_DIR = os.path.join(BASE, "../data/recordings")
    DATA_DIR       = os.path.join(BASE, "../data")

    total = sum(len(calls) for calls in RECORDINGS.values()) + 1
    count = 0

    print(f"Generating {total} call files (WAV + transcript JSON each)...\n")

    for phone, calls in RECORDINGS.items():
        for call in calls:
            count += 1
            print(f"[{count}/{total}] {call['filename']} — phone: {phone}")
            audio, transcript = build_call(call["customer"], call["agent"])
            save_call_files(audio, transcript, os.path.join(RECORDINGS_DIR, call["filename"]))
            print()

    count += 1
    print(f"[{count}/{total}] demo_call.wav — Priya live demo (4th call)")
    audio, transcript = build_call(DEMO_CALL["customer"], DEMO_CALL["agent"])
    save_call_files(audio, transcript, os.path.join(DATA_DIR, "demo_call.wav"))

    print(f"\nAll {total} files generated.")
    print("Pre-recorded calls: data/recordings/")
    print("Live demo call:     data/demo_call.wav")
    print("\nNext: run process_recordings.py to populate the database.")