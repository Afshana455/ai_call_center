# Agent Desk — Real-Time AI Assistant for Telecom Call Centers

Agent Desk is a real-time AI copilot built for telecom call center agents. It listens to live calls, analyses customer sentiment, detects intent, flags compliance issues, and suggests professional replies — all in real time, with zero cloud dependency.

---



| Feature | Description |
|---|---|
| 🎙️ **Live Call Transcription** | Streams and displays customer and agent speech line by line in real time |
| 🧠 **Sentiment Analysis** | Detects customer mood (Calm → Upset → Angry → Escalating) with a live timeline chart |
| 💬 **AI Suggested Replies** | Generates 3 contextual, professional reply options for the agent after each customer turn |
| 🚨 **Compliance Monitoring** | Automatically flags agent statements that violate policy (e.g. guaranteeing 100% uptime) |
| 🌐 **Multilingual Support** | Detects language switches mid-call and alerts the agent (Tamil, Hindi, Telugu, Malayalam, Kannada, and more) |
| 📋 **Caller History & Churn Risk** | Shows repeat caller history, unresolved issues, and calculated churn risk percentage before and during the call |
| 📝 **Post-Call Summary** | Auto-generates a structured summary at the end of every call |
| 🔍 **Supervisor Audit Log** | Tracks which AI suggestions were used or dismissed by the agent |
| 📚 **Knowledge Base Search** | Retrieves relevant policy snippets from the knowledge base in real time during the call |

---

## Tech Stack

### Backend
- **FastAPI** — REST API and WebSocket server
- **Ollama + LLaMA 3.2 (3B)** — Local LLM for intent detection, sentiment, and reply generation
- **ChromaDB** — Local vector database for knowledge base search
- **SQLite** — Persistent call history, transcripts, and audit logs
- **pyttsx3** — Local text-to-speech for demo audio generation

### Frontend
- **React + Vite** — Fast, modern UI
- **Recharts** — Sentiment timeline chart
- **WebSocket** — Real-time communication with the backend

>  **Fully local** — No OpenAI, no cloud APIs, no data leaves your machine.

---

##  Project Structure

```
AI_call_Center/
├── backend/
│   ├── main.py                 # FastAPI app and WebSocket handler
│   ├── llama.py                # Ollama LLM integration
│   ├── database.py             # SQLite schema and queries
│   ├── knowledge_base.py       # ChromaDB vector store
│   ├── call_simulator.py       # Demo call streaming
│   ├── generate_audio.py       # Pre-recorded call generator
│   ├── process_recordings.py   # Populates DB from recordings
│   └── seed_data.py            # Seeds knowledge base
├── data/
│   └── knowledge_base/         # Policy text files (7 categories)
├── frontend/
│   └── src/
│       └── App.jsx             # Main React UI
└── README.md
```

---

##  Prerequisites

Make sure these are installed before running the project:

- [Python 3.10+](https://www.python.org/downloads/)
- [Node.js 18+](https://nodejs.org/)
- [Ollama](https://ollama.com/) — for running the local LLM

---

##  Setup & Installation

### 1. Clone the Repository

```bash
git clone https://github.com/Afshana455/ai_call_center
cd ai_call_center
```

### 2. Set Up Python Environment

```bash
python -m venv my_venv

# Windows
my_venv\Scripts\activate

# Mac / Linux
source my_venv/bin/activate
```

### 3. Install Python Dependencies

```bash
pip install fastapi uvicorn httpx chromadb pyttsx3 soundfile numpy
```

### 4. Pull the LLM Model via Ollama

```bash
ollama pull llama3.2:3b
```

### 5. Install Frontend Dependencies

```bash
cd frontend
npm install
cd ..
```

---

## Initialize the Database & Knowledge Base

```bash
cd backend

python generate_audio.py

python process_recordings.py

python seed_data.py
```

---

##  Running the App

### Start the Backend

```bash
cd backend
uvicorn main:app --reload --port 8000
```

### Start the Frontend (in a new terminal)

```bash
cd frontend
npm run dev
```

Open your browser at: **http://localhost:5173**

---

## How to Use

1. Open the app in your browser
2. The caller history panel loads automatically for the demo phone number
3. Click **Start Call** to begin the live demo call simulation
4. Watch as the transcript, sentiment, intent, and AI suggestions update in real time
5. Click any suggestion to mark it as used (tracked in the audit log)
6. After the call ends, view the auto-generated summary and supervisor audit log

---

## Who Is This For?

- **Call center agents** — Primary users, getting real-time guidance during live calls
- **Call center supervisors** — Reviewing audit logs and suggestion usage after calls
- **Telecom operations teams** — Monitoring compliance and escalation patterns
- **Developers** — Looking to build or extend local AI-powered support tooling

---

## Known Limitations

- Demo mode uses a fixed phone number (`9876543210`) and pre-scripted call audio
- LLM response time depends on your hardware — a GPU will significantly improve speed
- Multilingual support is detection-only; replies are generated in English

---

##  License

This project is for educational and demonstration purposes.
