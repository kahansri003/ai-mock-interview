import React, { useEffect, useState } from "react";
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer,
} from "recharts";
import { api } from "../api.js";

export default function Dashboard({ onStart }) {
  const [stats, setStats] = useState(null);
  const [history, setHistory] = useState([]);
  const [open, setOpen] = useState(null);
  const [detail, setDetail] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([api.stats(), api.history()])
      .then(([s, h]) => { setStats(s); setHistory(h); })
      .catch((e) => setError(e.message));
  }, []);

  async function toggle(id) {
    if (open === id) { setOpen(null); return; }
    setOpen(id);
    setDetail(await api.session(id));
  }

  if (error) return <p className="error">{error}</p>;
  if (!stats) return <p className="muted">Loading your progress...</p>;

  if (stats.sessions === 0) {
    return (
      <section className="empty">
        <h2>No interviews yet</h2>
        <p className="muted">Finish one practice round and your progress chart will appear here.</p>
        <button className="primary" onClick={onStart}>Start your first interview</button>
      </section>
    );
  }

  const first = stats.points[0].overall;
  const last = stats.points[stats.points.length - 1].overall;
  const change = (last - first).toFixed(1);

  return (
    <>
      <section className="summary">
        <div><span className="big">{stats.sessions}</span><span className="muted">interviews</span></div>
        <div><span className="big">{stats.answers}</span><span className="muted">answers scored</span></div>
        <div><span className="big">{stats.best}</span><span className="muted">best overall</span></div>
        <div>
          <span className="big">{change > 0 ? "+" : ""}{change}</span>
          <span className="muted">since your first round</span>
        </div>
        <button className="primary" onClick={onStart}>Practice now</button>
      </section>

      <section className="panel">
        <h2>Score per interview</h2>
        <div style={{ height: 300 }}>
          <ResponsiveContainer>
            <LineChart data={stats.points} margin={{ top: 8, right: 16, left: -16, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#d9dee7" />
              <XAxis dataKey="label" />
              <YAxis domain={[0, 10]} />
              <Tooltip />
              <Legend />
              <Line type="monotone" dataKey="overall" name="Overall" stroke="#1c2a48" strokeWidth={3} />
              <Line type="monotone" dataKey="content" name="Content" stroke="#2a8c82" />
              <Line type="monotone" dataKey="clarity" name="Clarity" stroke="#c98a1b" />
              <Line type="monotone" dataKey="confidence" name="Confidence" stroke="#7a5ea8" />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </section>

      <section className="panel">
        <h2>History</h2>
        <table>
          <thead>
            <tr><th>Date</th><th>Role</th><th>Answers</th><th>Overall</th><th></th></tr>
          </thead>
          <tbody>
            {history.map((h) => (
              <React.Fragment key={h.id}>
                <tr>
                  <td>{new Date(h.started_at + "Z").toLocaleString()}</td>
                  <td>{h.role}</td>
                  <td>{h.answered}</td>
                  <td><b>{h.overall}</b> / 10</td>
                  <td><button className="link" onClick={() => toggle(h.id)}>{open === h.id ? "Hide" : "Review"}</button></td>
                </tr>
                {open === h.id && detail && (
                  <tr><td colSpan={5}><AnswerList answers={detail.answers} /></td></tr>
                )}
              </React.Fragment>
            ))}
          </tbody>
        </table>
      </section>
    </>
  );
}

export function AnswerList({ answers }) {
  return (
    <div className="answers">
      {answers.map((a) => (
        <article key={a.id} className="answer">
          <h4>{a.question_text}</h4>
          <p className="said">"{a.transcript}"</p>
          <ScoreRow a={a} />
          <p>{a.feedback}</p>
          {a.better_answer && <p className="model"><b>Model answer: </b>{a.better_answer}</p>}
        </article>
      ))}
    </div>
  );
}

export function ScoreRow({ a }) {
  const items = [
    ["Content", a.content], ["Clarity", a.clarity], ["Confidence", a.confidence], ["Overall", a.overall],
  ];
  return (
    <div className="scores">
      {items.map(([label, v]) => (
        <div key={label} className="score">
          <div className="bar"><i style={{ width: `${v * 10}%` }} /></div>
          <span>{label} <b>{v}</b></span>
        </div>
      ))}
      <span className="muted small">{a.wpm} wpm · {a.filler_count} fillers</span>
    </div>
  );
}
