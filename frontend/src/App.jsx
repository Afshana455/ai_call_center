import { useState, useEffect, useRef } from "react"
import { AreaChart, Area, XAxis, YAxis, Tooltip, ResponsiveContainer } from "recharts"

const SENTIMENT_MAP = {
  calm:       { width: "20%",  color: "#00D4A0", glow: "rgba(0,212,160,0.4)",  label: "Calm",       score: 1 },
  upset:      { width: "50%",  color: "#FFB340", glow: "rgba(255,179,64,0.4)", label: "Upset",      score: 4 },
  angry:      { width: "78%",  color: "#FF5E5E", glow: "rgba(255,94,94,0.4)",  label: "Angry",      score: 7 },
  escalating: { width: "100%", color: "#FF2D2D", glow: "rgba(255,45,45,0.5)",  label: "Escalating", score: 10 },
}

function escColor(level) {
  if (level === "high")   return "#FF5E5E"
  if (level === "medium") return "#FFB340"
  return "#00D4A0"
}

export default function App() {
  const [callStarted,      setCallStarted]      = useState(false)
  const [transcript,       setTranscript]       = useState([])
  const [sentiment,        setSentiment]        = useState("calm")
  const [intent,           setIntent]           = useState("")
  const [knowledge,        setKnowledge]        = useState("")
  const [suggestions,      setSuggestions]      = useState([])
  const [suggestionIds,    setSuggestionIds]    = useState([])
  const [compliance,       setCompliance]       = useState(null)
  const [escalation,       setEscalation]       = useState("low")
  const [history,          setHistory]          = useState(null)
  const [summary,          setSummary]          = useState(null)
  const [callId,           setCallId]           = useState(null)
  const [connected,        setConnected]        = useState(false)
  const [callEnded,        setCallEnded]        = useState(false)
  const [sentimentHistory, setSentimentHistory] = useState([])
  const [usedSuggestions,  setUsedSuggestions]  = useState(new Set())
  const [tick,             setTick]             = useState(0)
  const [auditLog,         setAuditLog]         = useState([])
  const [suggestionsUsed,  setSuggestionsUsed]  = useState(0)
  const [langAlert,        setLangAlert]        = useState(null)
  const [churnRisk,        setChurnRisk]        = useState(0)

  const wsRef     = useRef(null)
  const bottomRef = useRef(null)

  useEffect(function() {
    if (!connected) return
    const t = setInterval(function() { setTick(function(p) { return p + 1 }) }, 1000)
    return function() { clearInterval(t) }
  }, [connected])

  useEffect(function() {
    fetch("http://localhost:8000/call-start/9876543210")
      .then(function(r) { return r.json() })
      .then(function(d) {
        setHistory(d)
        if (d.churn_risk !== undefined) setChurnRisk(d.churn_risk)
      })
      .catch(function(e) { console.error(e) })
  }, [])

  useEffect(function() {
    if (!callStarted) return
    const ws = new WebSocket("ws://localhost:8000/ws/call")
    wsRef.current = ws

    ws.onopen = function() { setConnected(true) }

    ws.onmessage = function(e) {
      const msg = JSON.parse(e.data)

      if (msg.event === "customer_loaded") {
        setHistory(msg)
        if (msg.churn_risk !== undefined) setChurnRisk(msg.churn_risk)
      }

      if (msg.event === "transcript_line") {
        setTranscript(function(p) {
          return [...p, { speaker: msg.speaker, text: msg.text, ts: new Date().toLocaleTimeString() }]
        })
        setSentiment(msg.sentiment || "calm")
        setIntent(msg.intent || "")
        setKnowledge(msg.knowledge || "")
        setSuggestions(msg.suggestions || [])
        setSuggestionIds(msg.suggestion_ids || [])
        if (msg.compliance) setCompliance(msg.compliance)
        setEscalation(msg.escalation || "low")
        setCallId(msg.call_id)
        if (msg.lang_alert) setLangAlert(msg.lang_alert)
        setSentimentHistory(function(p) {
          return [...p, {
            t: p.length + 1,
            v: (SENTIMENT_MAP[msg.sentiment] || SENTIMENT_MAP.calm).score
          }]
        })
      }

      if (msg.event === "call_ended") {
        setSummary(msg.summary)
        setCallEnded(true)
        setConnected(false)
        if (msg.audit_log) setAuditLog(msg.audit_log)
        if (msg.suggestions_used !== undefined) setSuggestionsUsed(msg.suggestions_used)
      }
    }

    ws.onerror = function(e) { console.error(e) }
    ws.onclose = function() { setConnected(false) }

    return function() { ws.close() }
  }, [callStarted])

  useEffect(function() {
    if (bottomRef.current) {
      bottomRef.current.scrollIntoView({ behavior: "smooth" })
    }
  }, [transcript])

  const handleSuggestion = function(idx) {
    const sid = suggestionIds[idx]
    if (!sid || usedSuggestions.has(idx)) return
    setUsedSuggestions(function(p) { return new Set([...p, idx]) })
    fetch("http://localhost:8000/suggestion-used", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ suggestion_id: sid })
    })
  }

  const sc   = SENTIMENT_MAP[sentiment] || SENTIMENT_MAP.calm
  const mins = String(Math.floor(tick / 60)).padStart(2, "0")
  const secs = String(tick % 60).padStart(2, "0")

  return (
    <>
      <style>{`
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');
        *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }
        :root {
          --bg: #070B14; --sur: #0D1220; --sur2: #111827;
          --b: rgba(255,255,255,0.07); --b2: rgba(255,255,255,0.13);
          --t1: #F0F2F8; --t2: #8890AA; --t3: #4A5068;
          --green: #00D4A0; --amber: #FFB340; --red: #FF5E5E;
          --purple: #7B6FE8; --blue: #4A9EFF;
          --mono: 'JetBrains Mono', monospace;
          --sans: 'Inter', sans-serif;
        }
        html, body { background: var(--bg); color: var(--t1); font-family: var(--sans); min-height: 100vh; }
        ::-webkit-scrollbar { width: 3px; height: 3px; }
        ::-webkit-scrollbar-track { background: transparent; }
        ::-webkit-scrollbar-thumb { background: rgba(255,255,255,0.1); border-radius: 2px; }
        .wrap {
          min-height: 100vh; background: var(--bg); padding: 14px 16px 24px;
          background-image:
            radial-gradient(ellipse 700px 400px at 10% 0%, rgba(0,212,160,0.05) 0%, transparent 60%),
            radial-gradient(ellipse 600px 500px at 90% 90%, rgba(123,111,232,0.07) 0%, transparent 60%),
            radial-gradient(ellipse 400px 300px at 55% 45%, rgba(74,158,255,0.03) 0%, transparent 70%);
        }
        .topbar { display: flex; align-items: center; justify-content: space-between; background: var(--sur); border: 1px solid var(--b); border-radius: 16px; padding: 12px 18px; margin-bottom: 12px; gap: 12px; }
        .logo-area { display: flex; align-items: center; gap: 10px; }
        .logo-icon { width: 36px; height: 36px; border-radius: 10px; flex-shrink: 0; background: linear-gradient(135deg, #00D4A0, #4A9EFF); display: flex; align-items: center; justify-content: center; font-size: 18px; box-shadow: 0 0 20px rgba(0,212,160,0.25); }
        .logo-name { font-size: 15px; font-weight: 700; color: var(--t1); letter-spacing: -0.3px; }
        .logo-sub  { font-size: 10px; color: var(--t3); font-family: var(--mono); margin-top: 2px; }
        .topbar-mid { display: flex; align-items: center; gap: 7px; flex: 1; justify-content: center; flex-wrap: wrap; }
        .topbar-right { display: flex; align-items: center; gap: 8px; flex-shrink: 0; }
        .chip { display: flex; align-items: center; gap: 5px; background: rgba(255,255,255,0.04); border: 1px solid var(--b); border-radius: 20px; padding: 4px 12px; font-size: 11px; color: var(--t2); font-family: var(--mono); }
        .chip-dot { width: 6px; height: 6px; border-radius: 50%; flex-shrink: 0; }
        @keyframes blink { 0%,100%{opacity:1} 50%{opacity:0.25} }
        .blink { animation: blink 1.1s ease-in-out infinite; }
        .btn-start { background: linear-gradient(135deg, #00D4A0, #00A87A); border: none; border-radius: 20px; padding: 8px 22px; font-size: 12px; font-weight: 700; color: #001A12; cursor: pointer; font-family: var(--sans); display: flex; align-items: center; gap: 7px; transition: all 0.2s; box-shadow: 0 4px 20px rgba(0,212,160,0.35); letter-spacing: 0.2px; }
        .btn-start:hover { transform: translateY(-2px); box-shadow: 0 8px 24px rgba(0,212,160,0.45); }
        .btn-start:active { transform: translateY(0); }
        @keyframes alertIn { from{opacity:0;transform:scale(0.96) translateY(-5px)} to{opacity:1;transform:scale(1) translateY(0)} }
        @keyframes slideDown { from{opacity:0;transform:translateY(-7px)} to{opacity:1;transform:translateY(0)} }
        .compliance-alert { background: linear-gradient(135deg, rgba(255,45,45,0.13), rgba(255,94,94,0.05)); border: 1px solid rgba(255,94,94,0.4); border-left: 3px solid #FF5E5E; border-radius: 14px; padding: 12px 16px; margin-bottom: 12px; display: flex; gap: 12px; align-items: flex-start; animation: alertIn 0.35s cubic-bezier(0.34,1.56,0.64,1); }
        .alert-icon { width: 34px; height: 34px; flex-shrink: 0; border-radius: 9px; background: rgba(255,94,94,0.15); border: 1px solid rgba(255,94,94,0.3); display: flex; align-items: center; justify-content: center; font-size: 15px; }
        .alert-title { font-size: 10px; font-weight: 800; color: #FF5E5E; letter-spacing: 1.2px; text-transform: uppercase; font-family: var(--mono); margin-bottom: 4px; }
        .alert-text  { font-size: 12px; color: #FFAAAA; line-height: 1.55; }
        .lang-alert { background: rgba(74,158,255,0.08); border: 1px solid rgba(74,158,255,0.25); border-left: 3px solid var(--blue); border-radius: 14px; padding: 10px 16px; margin-bottom: 12px; font-size: 12px; font-weight: 600; color: var(--blue); display: flex; align-items: center; gap: 8px; animation: alertIn 0.35s ease-out; }
        .esc-alert { background: rgba(255,179,64,0.08); border: 1px solid rgba(255,179,64,0.25); border-left: 3px solid var(--amber); border-radius: 14px; padding: 10px 16px; margin-bottom: 12px; font-size: 12px; font-weight: 600; color: var(--amber); display: flex; align-items: center; gap: 8px; }
        .repeat-banner { background: linear-gradient(135deg, rgba(255,179,64,0.1), rgba(255,179,64,0.04)); border: 1px solid rgba(255,179,64,0.25); border-radius: 14px; padding: 12px 16px; margin-bottom: 12px; animation: slideDown 0.4s ease-out; }
        .repeat-title { font-size: 12px; font-weight: 700; color: var(--amber); margin-bottom: 9px; display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
        .r-dot { width:7px; height:7px; border-radius:50%; background:var(--amber); box-shadow:0 0 8px var(--amber); flex-shrink:0; }
        .churn-badge { margin-left: auto; font-size: 10px; font-family: var(--mono); font-weight: 700; background: rgba(255,94,94,0.15); color: #FF5E5E; border: 1px solid rgba(255,94,94,0.3); border-radius: 6px; padding: 2px 10px; }
        .h-rows { display: flex; flex-direction: column; gap: 4px; }
        .h-row { display: flex; align-items: center; gap: 8px; background: rgba(255,255,255,0.03); border: 1px solid var(--b); border-radius: 8px; padding: 5px 10px; font-size: 11px; }
        .badge { border-radius: 5px; padding: 2px 8px; font-size: 10px; font-weight: 600; font-family: var(--mono); flex-shrink: 0; }
        .badge.ok  { background: rgba(0,212,160,0.12); color: var(--green); border: 1px solid rgba(0,212,160,0.2); }
        .badge.bad { background: rgba(255,94,94,0.12);  color: #FF8080;     border: 1px solid rgba(255,94,94,0.2); }
        .h-issue { color: var(--t1); text-transform: capitalize; flex: 1; }
        .h-time  { color: var(--t3); font-family: var(--mono); font-size: 10px; flex-shrink: 0; }
        .main-grid { display: grid; grid-template-columns: 1.05fr 1.15fr 0.85fr; gap: 12px; align-items: start; }
        .card { background: var(--sur); border: 1px solid var(--b); border-radius: 16px; overflow: hidden; transition: border-color 0.3s; }
        .card:hover { border-color: var(--b2); }
        .card-head { padding: 10px 14px; border-bottom: 1px solid var(--b); display: flex; align-items: center; justify-content: space-between; }
        .card-title { font-size: 10px; font-weight: 700; color: var(--t3); letter-spacing: 1.3px; text-transform: uppercase; font-family: var(--mono); }
        .card-badge { font-size: 10px; font-family: var(--mono); color: var(--t3); background: rgba(255,255,255,0.04); border: 1px solid var(--b); border-radius: 10px; padding: 2px 8px; }
        .t-body { height: 410px; overflow-y: auto; padding: 10px; }
        .t-empty { height: 100%; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 12px; color: var(--t3); }
        .t-ring { width: 44px; height: 44px; border-radius: 50%; border: 2px solid rgba(255,255,255,0.06); border-top-color: rgba(255,255,255,0.2); animation: spin 2.5s linear infinite; }
        @keyframes spin { to { transform: rotate(360deg); } }
        .t-empty-msg { font-size: 12px; text-align: center; }
        .t-line { margin-bottom: 7px; padding: 8px 11px; border-radius: 10px; animation: lineIn 0.3s ease-out; }
        @keyframes lineIn { from{opacity:0;transform:translateX(-5px)} to{opacity:1;transform:translateX(0)} }
        .t-line.C { background: rgba(74,158,255,0.08); border: 1px solid rgba(74,158,255,0.14); border-left: 2px solid var(--blue); }
        .t-line.A { background: rgba(0,212,160,0.06); border: 1px solid rgba(0,212,160,0.12); border-left: 2px solid var(--green); }
        .t-meta { display: flex; align-items: center; justify-content: space-between; margin-bottom: 4px; }
        .t-spk { font-size: 9px; font-weight: 800; letter-spacing: 1.2px; text-transform: uppercase; font-family: var(--mono); }
        .t-spk.C { color: var(--blue); } .t-spk.A { color: var(--green); }
        .t-ts   { font-size: 9px; color: var(--t3); font-family: var(--mono); }
        .t-text { font-size: 12px; color: #C8CBE0; line-height: 1.55; }
        .copilot-col { display: flex; flex-direction: column; gap: 10px; }
        .sent-body { padding: 14px; }
        .sent-top { display: flex; align-items: center; justify-content: space-between; margin-bottom: 12px; }
        .sent-lbl { font-size: 10px; font-weight: 700; color: var(--t3); letter-spacing: 1px; text-transform: uppercase; font-family: var(--mono); }
        .sent-val { font-size: 13px; font-weight: 700; transition: color 0.5s; display: flex; align-items: center; gap: 6px; }
        .sent-dot { width: 8px; height: 8px; border-radius: 50%; flex-shrink: 0; transition: background 0.5s, box-shadow 0.5s; }
        .sent-track { background: rgba(255,255,255,0.06); border-radius: 8px; height: 10px; overflow: hidden; margin-bottom: 12px; box-shadow: inset 0 2px 4px rgba(0,0,0,0.4); }
        .sent-fill { height: 100%; border-radius: 8px; transition: width 0.7s cubic-bezier(0.4,0,0.2,1), background 0.6s; }
        .sent-steps { display: grid; grid-template-columns: repeat(4,1fr); gap: 4px; }
        .sent-step { text-align: center; padding: 5px 2px; border-radius: 8px; font-size: 10px; font-weight: 500; font-family: var(--mono); border: 1px solid transparent; transition: all 0.3s; }
        .sent-step.on { font-weight: 700; }
        .chart-body { padding: 10px 12px 8px; }
        .intent-body { padding: 12px 14px; }
        .intent-pill { display: inline-flex; align-items: center; gap: 8px; background: rgba(123,111,232,0.12); border: 1px solid rgba(123,111,232,0.25); border-radius: 10px; padding: 8px 14px; font-size: 13px; font-weight: 600; color: #B0A8F0; text-transform: capitalize; letter-spacing: 0.2px; }
        .intent-dot { width: 8px; height: 8px; border-radius: 50%; background: var(--purple); box-shadow: 0 0 8px var(--purple); }
        .sugg-body { padding: 10px; }
        .sugg-empty { padding: 14px; text-align: center; font-size: 11px; color: var(--t3); }
        .sugg-btn { display: block; width: 100%; text-align: left; border-radius: 10px; padding: 10px 12px; margin-bottom: 7px; font-size: 12px; cursor: pointer; line-height: 1.5; font-family: var(--sans); transition: all 0.2s; }
        .sugg-btn:last-child { margin-bottom: 0; }
        .sugg-btn.fresh { background: rgba(123,111,232,0.1); border: 1px solid rgba(123,111,232,0.22); color: #B8B0F0; }
        .sugg-btn.fresh:hover { background: rgba(123,111,232,0.2); border-color: rgba(123,111,232,0.45); color: #D4D0FC; transform: translateX(4px); }
        .sugg-btn.used { background: rgba(0,212,160,0.06); border: 1px solid rgba(0,212,160,0.18); color: #00C896; cursor: default; }
        .sugg-num { font-size: 9px; font-family: var(--mono); color: var(--t3); margin-bottom: 4px; display: flex; align-items: center; justify-content: space-between; }
        .used-tag { font-size: 9px; font-family: var(--mono); color: var(--green); font-weight: 700; }
        .kb-body { padding: 12px 14px; }
        .kb-src { font-size: 9px; font-family: var(--mono); color: rgba(0,212,160,0.55); text-transform: uppercase; letter-spacing: 0.8px; margin-bottom: 8px; padding-bottom: 6px; border-bottom: 1px solid rgba(0,212,160,0.1); }
        .kb-text { font-size: 11px; color: #7ECFBF; line-height: 1.75; max-height: 170px; overflow-y: auto; }
        .kb-empty { font-size: 11px; color: var(--t3); padding: 4px 0; }
        .info-body { padding: 12px 14px; }
        .info-row { display: flex; justify-content: space-between; align-items: center; padding: 7px 0; border-bottom: 1px solid rgba(255,255,255,0.04); }
        .info-row:last-child { border-bottom: none; }
        .info-k { font-size: 10px; color: var(--t3); font-family: var(--mono); text-transform: uppercase; letter-spacing: 0.5px; }
        .info-v { font-size: 12px; color: var(--t1); font-weight: 500; text-align: right; max-width: 58%; word-break: break-word; }
        .summary-card { background: linear-gradient(135deg, rgba(0,212,160,0.1), rgba(0,212,160,0.04)); border: 1px solid rgba(0,212,160,0.22); border-radius: 16px; padding: 14px; animation: slideDown 0.5s ease-out; }
        .summary-lbl { font-size: 9px; font-weight: 800; color: var(--green); letter-spacing: 1.5px; text-transform: uppercase; font-family: var(--mono); margin-bottom: 10px; display: flex; align-items: center; gap: 7px; }
        .s-dot { width: 6px; height: 6px; border-radius: 50%; background: var(--green); box-shadow: 0 0 8px var(--green); }
        .summary-text { font-size: 12px; color: #8ECFC0; line-height: 1.75; }
        .audit-table { background: var(--sur2); border: 1px solid var(--b); border-radius: 14px; overflow: hidden; margin-top: 10px; animation: slideDown 0.5s ease-out; }
        .audit-head { padding: 10px 14px; border-bottom: 1px solid var(--b); display: flex; justify-content: space-between; align-items: center; }
        .audit-entry { display: flex; gap: 8px; align-items: flex-start; padding: 8px 10px; border-bottom: 1px solid rgba(255,255,255,0.03); }
        .audit-entry:last-child { border-bottom: none; }
        .audit-status { font-size: 9px; font-family: var(--mono); padding: 2px 7px; border-radius: 5px; flex-shrink: 0; margin-top: 2px; font-weight: 700; }
        .audit-status.used { background: rgba(0,212,160,0.12); color: var(--green); border: 1px solid rgba(0,212,160,0.2); }
        .audit-status.dismissed { background: rgba(255,255,255,0.04); color: var(--t3); border: 1px solid var(--b); }
        .audit-text { font-size: 11px; color: var(--t2); line-height: 1.5; flex: 1; }
        .audit-time { font-size: 9px; color: var(--t3); font-family: var(--mono); flex-shrink: 0; }
        .audit-link-body { padding: 10px 14px; font-size: 11px; color: var(--t3); font-family: var(--mono); display: flex; align-items: center; gap: 7px; }
        .audit-link-body a { color: var(--purple); text-decoration: none; transition: color 0.2s; }
        .audit-link-body a:hover { color: #B0A8F0; }
        .col-r { display: flex; flex-direction: column; gap: 10px; }
      `}</style>

      <div className="wrap">

        <div className="topbar">
          <div className="logo-area">
            <div className="logo-icon">&#128225;</div>
            <div>
              <div className="logo-name">NovaSense — AI Copilot</div>
              <div className="logo-sub">telecom call center intelligence v4.0</div>
            </div>
          </div>
          <div className="topbar-mid">
            {!callStarted && !callEnded && (
              <div className="chip">
                <div className="chip-dot" style={{ background: "#4A5068" }} />
                standby
              </div>
            )}
            {callStarted && !callEnded && (
              <div className="chip" style={{ borderColor: "rgba(255,94,94,0.3)", color: "#FF8080", background: "rgba(255,94,94,0.06)" }}>
                <div className="chip-dot blink" style={{ background: "#FF5E5E" }} />
                {mins}:{secs}
              </div>
            )}
            {intent && (
              <div className="chip" style={{ borderColor: "rgba(123,111,232,0.35)", color: "#A99FEC", background: "rgba(123,111,232,0.08)" }}>
                <div className="chip-dot" style={{ background: "#7B6FE8" }} />
                {intent.replace(/_/g, " ")}
              </div>
            )}
            {callEnded && (
              <div className="chip" style={{ borderColor: "rgba(0,212,160,0.3)", color: "#00D4A0" }}>
                <div className="chip-dot" style={{ background: "#00D4A0" }} />
                call ended
              </div>
            )}
          </div>
          <div className="topbar-right">
            {!callStarted && !callEnded && (
              <button className="btn-start" onClick={function() { setCallStarted(true) }}>
                &#9654;&nbsp;&nbsp;Start Call
              </button>
            )}
            {callStarted && !callEnded && (
              <div className="chip" style={{ borderColor: "rgba(255,94,94,0.3)", color: "#FF8080", background: "rgba(255,94,94,0.07)" }}>
                <div className="chip-dot blink" style={{ background: "#FF5E5E" }} />
                Recording
              </div>
            )}
          </div>
        </div>

        {history && history.is_repeat && (
          <div className="repeat-banner">
            <div className="repeat-title">
              <div className="r-dot" />
              Repeat caller — {history.total_calls} previous calls on record
              {churnRisk > 50 && (
                <span className="churn-badge">CHURN RISK {churnRisk}%</span>
              )}
            </div>
            <div className="h-rows">
              {history.history && history.history.map(function(h, i) {
                return (
                  <div key={i} className="h-row">
                    <span className={"badge " + (h.resolved ? "ok" : "bad")}>
                      {h.resolved ? "resolved" : "unresolved"}
                    </span>
                    <span className="h-issue">{h.issue ? h.issue.replace(/_/g, " ") : "unknown"}</span>
                    <span className="h-time">{h.time ? h.time.slice(0, 10) : "—"}</span>
                  </div>
                )
              })}
            </div>
          </div>
        )}

        {langAlert && (
          <div className="lang-alert">
            &#9670; {langAlert}
          </div>
        )}

        {compliance && (
          <div className="compliance-alert">
            <div className="alert-icon">&#9888;</div>
            <div>
              <div className="alert-title">Compliance Violation Detected</div>
              <div className="alert-text">{compliance}</div>
            </div>
          </div>
        )}

        {escalation === "high" && (
          <div className="esc-alert">
            &#9650; High escalation risk — consider transferring to senior supervisor
          </div>
        )}

        <div className="main-grid">

          <div className="card">
            <div className="card-head">
              <span className="card-title">Live transcript</span>
              {transcript.length > 0 && <span className="card-badge">{transcript.length} lines</span>}
            </div>
            <div className="t-body">
              {transcript.length === 0 ? (
                <div className="t-empty">
                  <div className="t-ring" />
                  <div className="t-empty-msg">
                    {callStarted ? "Processing audio..." : "Click Start Call to begin"}
                  </div>
                </div>
              ) : (
                transcript.map(function(t, i) {
                  const isC = t.speaker === "CUSTOMER"
                  return (
                    <div key={i} className={"t-line " + (isC ? "C" : "A")}>
                      <div className="t-meta">
                        <span className={"t-spk " + (isC ? "C" : "A")}>{t.speaker}</span>
                        <span className="t-ts">{t.ts}</span>
                      </div>
                      <div className="t-text">{t.text}</div>
                    </div>
                  )
                })
              )}
              <div ref={bottomRef} />
            </div>
          </div>

          <div className="copilot-col">

            <div className="card">
              <div className="card-head"><span className="card-title">Sentiment analysis</span></div>
              <div className="sent-body">
                <div className="sent-top">
                  <span className="sent-lbl">Customer mood</span>
                  <span className="sent-val" style={{ color: sc.color }}>
                    <span className="sent-dot" style={{ background: sc.color, boxShadow: "0 0 8px " + sc.glow }} />
                    {sc.label}
                  </span>
                </div>
                <div className="sent-track">
                  <div className="sent-fill" style={{ width: sc.width, background: "linear-gradient(to right, " + sc.color + "77, " + sc.color + ")" }} />
                </div>
                <div className="sent-steps">
                  {Object.entries(SENTIMENT_MAP).map(function(entry) {
                    const k = entry[0], v = entry[1], isOn = sentiment === k
                    return (
                      <div key={k} className={"sent-step " + (isOn ? "on" : "")}
                        style={{ color: isOn ? v.color : "var(--t3)", background: isOn ? v.color + "14" : "transparent", borderColor: isOn ? v.color + "44" : "transparent" }}>
                        {v.label}
                      </div>
                    )
                  })}
                </div>
              </div>
            </div>

            {sentimentHistory.length > 1 && (
              <div className="card">
                <div className="card-head">
                  <span className="card-title">Sentiment timeline</span>
                  <span className="card-badge">{sentimentHistory.length} pts</span>
                </div>
                <div className="chart-body">
                  <ResponsiveContainer width="100%" height={72}>
                    <AreaChart data={sentimentHistory}>
                      <defs>
                        <linearGradient id="sg" x1="0" y1="0" x2="0" y2="1">
                          <stop offset="5%"  stopColor={sc.color} stopOpacity={0.35} />
                          <stop offset="95%" stopColor={sc.color} stopOpacity={0} />
                        </linearGradient>
                      </defs>
                      <XAxis dataKey="t" hide={true} />
                      <YAxis domain={[0, 10]} hide={true} />
                      <Tooltip
                        formatter={function(v) { return [v, "Score"] }}
                        contentStyle={{ background: "#0D1220", border: "1px solid rgba(255,255,255,0.1)", borderRadius: "8px", fontSize: "11px", color: "#C8CBD8" }}
                      />
                      <Area type="monotone" dataKey="v" stroke={sc.color} strokeWidth={2} fill="url(#sg)" dot={false} />
                    </AreaChart>
                  </ResponsiveContainer>
                </div>
              </div>
            )}

            {intent && (
              <div className="card">
                <div className="card-head"><span className="card-title">Intent detection</span></div>
                <div className="intent-body">
                  <div className="intent-pill">
                    <div className="intent-dot" />
                    {intent.replace(/_/g, " ")}
                  </div>
                </div>
              </div>
            )}

            <div className="card">
              <div className="card-head">
                <span className="card-title">Response suggestions</span>
                {suggestions.length > 0 && <span className="card-badge">{suggestions.length} options</span>}
              </div>
              {!callEnded && suggestions.length > 0 ? (
                <div className="sugg-body">
                  {suggestions.map(function(s, i) {
                    const isUsed = usedSuggestions.has(i)
                    return (
                      <button key={i} className={"sugg-btn " + (isUsed ? "used" : "fresh")} onClick={function() { handleSuggestion(i) }}>
                        <div className="sugg-num">
                          <span>Reply {i + 1}</span>
                          {isUsed && <span className="used-tag">&#10003; USED</span>}
                        </div>
                        {s}
                      </button>
                    )
                  })}
                </div>
              ) : (
                <div className="sugg-empty">
                  {callEnded ? "Call ended" : callStarted ? "Waiting for conversation..." : "Suggestions appear here during call"}
                </div>
              )}
            </div>

            {summary && (
              <div className="summary-card">
                <div className="summary-lbl"><div className="s-dot" /> Post-call summary — auto generated</div>
                <div className="summary-text">{summary}</div>
              </div>
            )}

            {callEnded && auditLog.length > 0 && (
              <div className="audit-table">
                <div className="audit-head">
                  <span className="card-title">Supervisor audit log</span>
                  <span className="card-badge" style={{ color: "#00D4A0" }}>
                    {suggestionsUsed}/{auditLog.length} used
                  </span>
                </div>
                {auditLog.map(function(entry, i) {
                  return (
                    <div key={i} className="audit-entry">
                      <span className={"audit-status " + (entry.used ? "used" : "dismissed")}>
                        {entry.used ? "USED" : "DISMISSED"}
                      </span>
                      <span className="audit-text">{entry.text}</span>
                      <span className="audit-time">{entry.time ? entry.time.slice(11, 16) : ""}</span>
                    </div>
                  )
                })}
              </div>
            )}

          </div>

          <div className="col-r">

            <div className="card" style={{ borderColor: knowledge ? "rgba(0,212,160,0.15)" : "var(--b)" }}>
              <div className="card-head">
                <span className="card-title" style={{ color: knowledge ? "rgba(0,212,160,0.6)" : "var(--t3)" }}>Relevant policy</span>
              </div>
              <div className="kb-body">
                {knowledge ? (
                  <div>
                    <div className="kb-src">Knowledge base match</div>
                    <div className="kb-text">{knowledge}</div>
                  </div>
                ) : (
                  <div className="kb-empty">
                    {callStarted ? "Searching knowledge base..." : "Policy will appear here during call"}
                  </div>
                )}
              </div>
            </div>

            <div className="card">
              <div className="card-head"><span className="card-title">Call info</span></div>
              <div className="info-body">
                <div className="info-row">
                  <span className="info-k">Phone</span>
                  <span className="info-v" style={{ fontFamily: "var(--mono)", fontSize: "11px" }}>9876543210</span>
                </div>
                <div className="info-row">
                  <span className="info-k">Call ID</span>
                  <span className="info-v" style={{ fontFamily: "var(--mono)", fontSize: "11px" }}>{callId || "—"}</span>
                </div>
                <div className="info-row">
                  <span className="info-k">Intent</span>
                  <span className="info-v" style={{ textTransform: "capitalize" }}>{intent ? intent.replace(/_/g, " ") : "—"}</span>
                </div>
                <div className="info-row">
                  <span className="info-k">Escalation</span>
                  <span className="info-v" style={{ color: escColor(escalation), fontWeight: 700 }}>{escalation}</span>
                </div>
                <div className="info-row">
                  <span className="info-k">Churn risk</span>
                  <span className="info-v" style={{ color: churnRisk > 60 ? "#FF5E5E" : churnRisk > 30 ? "#FFB340" : "#00D4A0", fontWeight: 700 }}>
                    {churnRisk}%
                  </span>
                </div>
                <div className="info-row">
                  <span className="info-k">Status</span>
                  <span className="info-v" style={{ color: callEnded ? "#4A5068" : connected ? "#00D4A0" : callStarted ? "#FFB340" : "#4A5068" }}>
                    {callEnded ? "Ended" : connected ? "Live" : callStarted ? "Connecting..." : "Standby"}
                  </span>
                </div>
              </div>
            </div>

            {callId && (
              <div className="card">
                <div className="card-head"><span className="card-title">Supervisor audit</span></div>
                <div className="audit-link-body">
                  <span>&#8594;</span>
                  <a href={"http://localhost:8000/audit/" + callId} target="_blank" rel="noreferrer">
                    View full log #{callId}
                  </a>
                </div>
              </div>
            )}

          </div>
        </div>
      </div>
    </>
  )
}