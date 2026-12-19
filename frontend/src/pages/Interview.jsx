import React, { useEffect, useRef, useState } from "react";
import { api } from "../api.js";
import { useSpeech, speak } from "../hooks/useSpeech.js";
import { AnswerList, ScoreRow } from "./Dashboard.jsx";

export default function Interview({ onDone }) {
  const [roles, setRoles] = useState([]);
  const [role, setRole] = useState("");
  const [count, setCount] = useState(5);
  const [session, setSession] = useState(null);   // { session_id, questions }
  const [index, setIndex] = useState(0);
  const [result, setResult] = useState(null);     // score for current answer
  const [summary, setSummary] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const sp = useSpeech();

  useEffect(() => {
    api.roles().then((r) => { setRoles(r); if (r[0]) setRole(r[0].role); }).catch((e) => setError(e.message));
  }, []);

  const question = session?.questions[index];

  // read each question aloud when it appears
  useEffect(() => {
    if (question && !result) speak(question.text);
    return () => window.speechSynthesis?.cancel();
  }, [question?.id]);

  async function begin() {
    setError(""); setBusy(true);
    try {
      const s = await api.startSession(role, count);
      setSession(s); setIndex(0); setResult(null); setSummary(null); sp.reset();
    } catch (e) { setError(e.message); } finally { setBusy(false); }
  }

  async function submit() {
    if (sp.listening) sp.stop();
    const text = sp.transcript.trim();
    if (text.split(/\s+/).length < 3) { setError("Say a bit more before submitting."); return; }
    setError(""); setBusy(true);
    try {
      const r = await api.submitAnswer(session.session_id, {
        question_id: question.id,
        transcript: text,
        duration_sec: Math.max(sp.seconds, 1),
      });
      setResult(r);
    } catch (e) { setError(e.message); } finally { setBusy(false); }
  }

  async function next() {
    sp.reset(); setResult(null);
    if (index + 1 < session.questions.length) { setIndex(index + 1); return; }
    setBusy(true);
    try { setSummary(await api.finish(session.session_id)); }
    catch (e) { setError(e.message); }
    finally { setBusy(false); }
  }

  // ---- screens ----
  if (summary) {
    return (
      <section className="panel">
        <h2>Interview complete</h2>
        <p className="big-score">{summary.overall}<small> / 10 overall</small></p>
        <ScoreRow a={{ ...summary, wpm: "-", filler_count: "-" }} />
        <AnswerList answers={summary.answers} />
        <button className="primary" onClick={onDone}>See my progress</button>
      </section>
    );
  }

  if (!session) {
    return (
      <section className="panel setup">
        <h2>Choose an interview</h2>
        {!sp.supported && (
          <p className="error">
            This browser has no speech recognition. Open the app in Chrome or Edge to answer by voice.
          </p>
        )}
        <label>Role
          <select value={role} onChange={(e) => setRole(e.target.value)}>
            {roles.map((r) => <option key={r.role} value={r.role}>{r.role} ({r.questions} questions)</option>)}
          </select>
        </label>
        <label>Number of questions
          <select value={count} onChange={(e) => setCount(+e.target.value)}>
            {[3, 5, 7].map((n) => <option key={n} value={n}>{n}</option>)}
          </select>
        </label>
        {error && <p className="error">{error}</p>}
        <button className="primary" onClick={begin} disabled={busy || !role}>Start interview</button>
      </section>
    );
  }

  return (
    <section className="room">
      <p className="muted">Question {index + 1} of {session.questions.length} · {session.role}</p>
      <h2 className="question">{question.text}</h2>
      <button className="link" onClick={() => speak(question.text)}>Hear the question again</button>

      {!result ? (
        <>
          <div className="mic-area">
            <button
              className={sp.listening ? "mic live" : "mic"}
              onClick={sp.listening ? sp.stop : sp.start}
              disabled={busy}
              aria-label={sp.listening ? "Stop recording" : "Start recording"}
            >
              {sp.listening ? "Stop" : sp.transcript ? "Resume" : "Record"}
            </button>
            <span className="timer">{sp.seconds.toFixed(0)}s</span>
          </div>
          {sp.error && <p className="error">{sp.error}</p>}
          {sp.audioUrl && (
            <div className="recording-preview">
              <audio controls preload="metadata" src={sp.audioUrl}>
                Your browser does not support audio playback.
              </audio>
              <div className="row">
                <button className="link" type="button" onClick={sp.deleteAudio}>Delete recording</button>
                <button className="link" type="button" onClick={sp.reset}>Re-record</button>
              </div>
            </div>
          )}
          <label>Your answer (you can fix recognition mistakes before submitting)
            <textarea rows={6} value={sp.transcript} onChange={(e) => sp.setTranscript(e.target.value)}
              placeholder="Press Record and start speaking..." />
          </label>
          {error && <p className="error">{error}</p>}
          <div className="row">
            <button className="primary" onClick={submit} disabled={busy || !sp.transcript}>
              {busy ? "Scoring..." : "Submit answer"}
            </button>
            <button className="link" onClick={sp.reset}>Clear and retry</button>
          </div>
        </>
      ) : (
        <div className="result">
          <ScoreRow a={result} />
          <p>{result.feedback}</p>
          {result.better_answer && <p className="model"><b>Model answer: </b>{result.better_answer}</p>}
          <button className="primary" onClick={next} disabled={busy}>
            {index + 1 < session.questions.length ? "Next question" : "Finish interview"}
          </button>
        </div>
      )}
    </section>
  );
}
