import { useState, useEffect } from "react";

const API = "http://127.0.0.1:8000";

type SentenceLabel = { sentence: string; label: string; confidence: number };
type SemanticMatch = { requirement: string; best_resume_bullet: string; similarity: number; match: string };
type AnalyzeResult = {
  fit_score: number; skills_matched: string[]; skills_missing: string[];
  recommended_resume: string; red_flags: string[];
  semantic_matches: SemanticMatch[]; fit_pitch: string; sentence_labels: SentenceLabel[];
};
type HistoryItem = {
  id: number; created_at: string; fit_score: number; recommended_resume: string; red_flags: string;
};

const labelChip: Record<string, { bg: string; fg: string }> = {
  required: { bg: "#f3e2de", fg: "#9c4a35" }, preferred: { bg: "#e0e7f0", fg: "#3c5676" },
  eligibility: { bg: "#f1e8d6", fg: "#846018" }, duty: { bg: "#e5def0", fg: "#5a4878" },
  step: { bg: "#dde9e0", fg: "#356049" },
};
function scoreColor(s: number) {
  if (s >= 70) return "#3f7d5c";
  if (s >= 40) return "#a9771f";
  return "#a84a35";
}

const styles = `
  * { box-sizing: border-box; }
  html, body, #root { height: 100%; margin: 0; }
  body { background: #f7f4ee; color: #2b2724; font-family: 'Segoe UI', system-ui, sans-serif; }
  .layout { display: flex; min-height: 100vh; }
  .sidebar { width: 220px; background: #262321; color: #c3bcb2; padding: 30px 0; flex-shrink: 0; display: flex; flex-direction: column; }
  .brand { font-family: Georgia, serif; font-size: 19px; font-weight: 600; color: #fff; padding: 0 26px 22px; letter-spacing: .3px; border-bottom: 1px solid #39342f; margin-bottom: 14px; }
  .nav-item { display: block; width: 100%; text-align: left; background: none; border: none; color: #a69e93; padding: 12px 26px; font-size: 14px; cursor: pointer; border-left: 3px solid transparent; transition: all .15s; }
  .nav-item:hover { color: #fff; }
  .nav-item.active { color: #fff; background: #2f2b28; border-left: 3px solid #a26b78; }
  .logout { margin: auto 26px 0; color: #a69e93; background: none; border: none; cursor: pointer; font-size: 13px; padding: 12px 0; text-align: left; }
  .logout:hover { color: #fff; }
  .content { flex: 1; padding: 44px 52px; max-width: 840px; }
  .page-title { font-family: Georgia, serif; margin: 0 0 6px; font-size: 26px; font-weight: 600; }
  .page-sub { margin: 0 0 28px; color: #8a847c; font-size: 14px; }
  textarea, input { width: 100%; padding: 12px; border-radius: 8px; border: 1px solid #ddd5c8; background: #fffdf9; font-size: 15px; color: #2b2724; }
  input { margin-top: 10px; }
  textarea { resize: vertical; }
  .btn { margin-top: 14px; padding: 11px 26px; border: none; border-radius: 8px; cursor: pointer; background: #7b3f4e; color: #fff; font-size: 14px; font-weight: 600; letter-spacing: .3px; transition: background .15s; }
  .btn:hover:not(:disabled) { background: #693442; }
  .btn:disabled { opacity: .45; cursor: default; }
  .btn.ghost { background: none; color: #7b3f4e; border: 1px solid #ddd5c8; margin-left: 8px; }
  .card { background: #fffdf9; border: 1px solid #ece5d8; border-radius: 10px; padding: 20px 22px; margin-top: 18px; box-shadow: 0 1px 2px rgba(60,50,40,.04); }
  .card h3 { margin: 0 0 12px; font-size: 12px; font-weight: 700; text-transform: uppercase; letter-spacing: 1px; color: #a26b78; }
  .scoreRow { display: flex; align-items: center; gap: 20px; }
  .scoreNum { font-family: Georgia, serif; font-size: 42px; font-weight: 700; line-height: 1; }
  .bar { height: 6px; background: #ece5d8; border-radius: 3px; margin-top: 10px; overflow: hidden; }
  .bar > span { display: block; height: 100%; }
  .chip { display: inline-block; padding: 2px 9px; border-radius: 5px; font-size: 12px; font-weight: 600; margin-right: 8px; }
  .flag { padding: 10px 13px; border-left: 3px solid #a4493a; background: #f6ece7; border-radius: 6px; margin-top: 8px; }
  .match { border: 1px solid #ece5d8; border-radius: 8px; padding: 13px; margin-top: 10px; }
  table { width: 100%; border-collapse: collapse; font-size: 14px; }
  th { text-align: left; color: #a26b78; font-weight: 700; padding: 10px; border-bottom: 2px solid #ece5d8; font-size: 11px; text-transform: uppercase; letter-spacing: .8px; }
  td { padding: 10px; border-bottom: 1px solid #f1ebe0; }
  .muted { color: #8a847c; }
  .login-wrap { min-height: 100vh; display: flex; align-items: center; justify-content: center; }
  .login-card { background: #fffdf9; border: 1px solid #ece5d8; border-radius: 12px; padding: 34px; width: 340px; box-shadow: 0 2px 10px rgba(60,50,40,.07); }
  .login-card h1 { font-family: Georgia, serif; font-size: 23px; margin: 0 0 4px; }
  .login-msg { margin-top: 14px; font-size: 13px; color: #a84a35; }
`;

function Login({ onLogin }: { onLogin: (t: string) => void }) {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [msg, setMsg] = useState("");

  async function submit(mode: "login" | "register") {
    setMsg("");
    try {
      const res = await fetch(`${API}/${mode}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username, password }),
      });
      const data = await res.json();
      if (mode === "register") {
        setMsg(data.error ? data.error : "Registered! Now log in.");
        return;
      }
      if (data.token) {
        localStorage.setItem("token", data.token);
        onLogin(data.token);
      } else {
        setMsg(data.error || "Login failed");
      }
    } catch {
      setMsg("Couldn't reach the backend.");
    }
  }

  return (
    <div className="login-wrap">
      <div className="login-card">
        <h1>Co-op Decoder</h1>
        <p className="muted" style={{ margin: "0 0 10px", fontSize: 13 }}>Log in or create an account.</p>
        <input placeholder="Username" value={username} onChange={(e) => setUsername(e.target.value)} />
        <input type="password" placeholder="Password" value={password} onChange={(e) => setPassword(e.target.value)} />
        <div>
          <button className="btn" onClick={() => submit("login")} disabled={!username || !password}>Log in</button>
          <button className="btn ghost" onClick={() => submit("register")} disabled={!username || !password}>Register</button>
        </div>
        {msg && <div className="login-msg">{msg}</div>}
      </div>
    </div>
  );
}

function Analyze({ token }: { token: string }) {
  const [text, setText] = useState("");
  const [result, setResult] = useState<AnalyzeResult | null>(null);
  const [loading, setLoading] = useState(false);

  async function analyze() {
    setLoading(true); setResult(null);
    try {
      const res = await fetch(`${API}/analyze`, {
        method: "POST",
        headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
        body: JSON.stringify({ text }),
      });
      setResult(await res.json());
    } catch { alert("Couldn't reach the backend."); }
    setLoading(false);
  }

  return (
    <div>
      <h2 className="page-title">Analyze a posting</h2>
      <p className="page-sub">Paste a Drexel co-op posting to check fit, red flags, and which resume to send.</p>
      <textarea value={text} onChange={(e) => setText(e.target.value)} placeholder="Paste a co-op posting here..." rows={8} />
      <br />
      <button className="btn" onClick={analyze} disabled={loading || text.trim() === ""}>{loading ? "Analyzing..." : "Analyze"}</button>

      {result && (
        <>
          <div className="card">
            <h3>Fit</h3>
            <div className="scoreRow">
              <div className="scoreNum" style={{ color: scoreColor(result.fit_score) }}>{result.fit_score}%</div>
              <div style={{ flex: 1 }}>
                <div>Recommended resume: <b>{result.recommended_resume}</b></div>
                <div className="bar"><span style={{ width: `${result.fit_score}%`, background: scoreColor(result.fit_score) }} /></div>
              </div>
            </div>
          </div>
          {result.red_flags.length > 0 && (
            <div className="card">
              <h3>Red flags</h3>
              {result.red_flags.map((f, i) => <div key={i} className="flag">{f}</div>)}
            </div>
          )}
          <div className="card">
            <h3>Skills</h3>
            <div>Have: {result.skills_matched.join(", ") || "none"}</div>
            <div style={{ marginTop: 4 }} className="muted">Missing: {result.skills_missing.join(", ") || "none"}</div>
          </div>
          <div className="card">
            <h3>Fit summary</h3>
            <p style={{ margin: 0, lineHeight: 1.6 }}>{result.fit_pitch}</p>
          </div>
          <div className="card">
            <h3>Sentence breakdown</h3>
            {result.sentence_labels.map((s, i) => {
              const c = labelChip[s.label] || { bg: "#eee", fg: "#555" };
              return (
                <div key={i} style={{ marginTop: 8 }}>
                  <span className="chip" style={{ background: c.bg, color: c.fg }}>{s.label}</span>
                  <span style={{ fontSize: 14 }}>{s.sentence}</span>
                </div>
              );
            })}
          </div>
          <div className="card">
            <h3>Requirements vs your resume</h3>
            {result.semantic_matches.map((m, i) => (
              <div key={i} className="match">
                <div style={{ fontSize: 14 }}>{m.requirement}</div>
                <div className="muted" style={{ marginTop: 4, fontSize: 13 }}>Closest bullet: {m.best_resume_bullet}</div>
                <div className="muted" style={{ marginTop: 4, fontSize: 13 }}>Match: {m.match} ({m.similarity})</div>
              </div>
            ))}
          </div>
        </>
      )}
    </div>
  );
}

function History({ token }: { token: string }) {
  const [items, setItems] = useState<HistoryItem[]>([]);
  useEffect(() => {
    fetch(`${API}/history`, { headers: { Authorization: `Bearer ${token}` } })
      .then((r) => r.json()).then(setItems).catch(() => setItems([]));
  }, [token]);
  return (
    <div>
      <h2 className="page-title">History</h2>
      <p className="page-sub">Every posting you've checked, newest first.</p>
      <div className="card">
        {items.length === 0 ? <p className="muted">No history yet. Analyze a posting first.</p> : (
          <table>
            <thead><tr><th>When</th><th>Fit</th><th>Resume</th><th>Red flags</th></tr></thead>
            <tbody>
              {items.map((it) => (
                <tr key={it.id}>
                  <td>{it.created_at.slice(0, 16)}</td>
                  <td style={{ color: scoreColor(it.fit_score), fontWeight: 600 }}>{it.fit_score}%</td>
                  <td>{it.recommended_resume}</td>
                  <td className="muted">{it.red_flags || "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}

function App() {
  const [token, setToken] = useState<string | null>(localStorage.getItem("token"));
  const [page, setPage] = useState<"analyze" | "history">("analyze");

  function logout() {
    localStorage.removeItem("token");
    setToken(null);
  }

  if (!token) {
    return (
      <>
        <style>{styles}</style>
        <Login onLogin={setToken} />
      </>
    );
  }

  return (
    <>
      <style>{styles}</style>
      <div className="layout">
        <aside className="sidebar">
          <div className="brand">Co-op Decoder</div>
          <nav>
            <button className={`nav-item ${page === "analyze" ? "active" : ""}`} onClick={() => setPage("analyze")}>Analyze</button>
            <button className={`nav-item ${page === "history" ? "active" : ""}`} onClick={() => setPage("history")}>History</button>
          </nav>
          <button className="logout" onClick={logout}>Log out</button>
        </aside>
        <main className="content">
          {page === "analyze" ? <Analyze token={token} /> : <History token={token} />}
        </main>
      </div>
    </>
  );
}

export default App;