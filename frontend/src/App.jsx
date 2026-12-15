import React, { useEffect, useMemo, useState } from "react";
import PlatformWorkspace, { LoginGate } from "./PlatformWorkspace";
import {
  Activity, AlertTriangle, BrainCircuit, CircleCheck, Clock3, Database,
  Network, Plus, RefreshCw, Shield, ShieldAlert, Siren, Wifi,
} from "lucide-react";
import {
  Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from "recharts";

const API = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

function StatCard({ title, value, note, icon: Icon, tone = "blue" }) {
  return <article className="stat-card">
    <div className="stat-top"><span>{title}</span><span className={`icon-wrap ${tone}`}><Icon size={18}/></span></div>
    <div className="stat-value">{value}</div><div className="stat-note">{note}</div>
  </article>;
}

export default function App() {
  const [token,setToken] = useState(() => localStorage.getItem("sentinelx_token") || "");
  const [user,setUser] = useState(() => { try{return JSON.parse(localStorage.getItem("sentinelx_user")||"null")}catch{return null} });
  const [alerts, setAlerts] = useState([]);
  const [metrics, setMetrics] = useState({ total_alerts: 0, by_severity: { low: 0, medium: 0, high: 0, critical: 0 } });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [activeTab, setActiveTab] = useState("Overview");
  const [selectedAlert, setSelectedAlert] = useState(null);
  const [updatingAlert, setUpdatingAlert] = useState(false);
  const navItems = [
    { label: "Overview", icon: Activity }, { label: "Threat alerts", icon: ShieldAlert },
    { label: "Network events", icon: Network }, { label: "AI detection", icon: BrainCircuit },
    { label: "Data sources", icon: Database }, { label: "Datasets", icon: Database },
    { label: "Incidents", icon: Siren }, { label: "Reports", icon: Activity },
    ...(user?.role !== "viewer" ? [{label:"Audit log",icon:Clock3}] : []), ...(user?.role === "admin" ? [{label:"User management",icon:Shield}] : []),
  ];

  async function refresh() {
    setLoading(true);
    try {
      const [a, m] = await Promise.all([fetch(`${API}/api/alerts`, { headers: { Authorization: `Bearer ${token}` } }), fetch(`${API}/api/metrics`, { headers: { Authorization: `Bearer ${token}` } })]);
      if (!a.ok || !m.ok) throw new Error(`API request failed (alerts: ${a.status}, metrics: ${m.status})`);
      setAlerts(await a.json());
      setMetrics(await m.json());
      setError("");
    } catch {
      setError("Cannot reach the API. Start the FastAPI backend on port 8000.");
    } finally { setLoading(false); }
  }

  async function updateAlertStatus(alertId, status) {
    setUpdatingAlert(true);
    try {
      const response = await fetch(`${API}/api/alerts/${alertId}/status`, {
        method: "PATCH", headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
        body: JSON.stringify({ status }),
      });
      if (!response.ok) throw new Error(`Status update failed (${response.status}): ${await response.text()}`);
      const updated = await response.json();
      setSelectedAlert(updated);
      await refresh();
      setSelectedAlert(updated);
      setError(`Alert status updated to ${status.replace("_", " ")}.`);
    } catch (e) { setError(e.message); }
    finally { setUpdatingAlert(false); }
  }

  async function generateDemo() {
    setLoading(true);
    try {
      const response = await fetch(`${API}/api/events`, {
        method: "POST", headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
        body: JSON.stringify({
          source_ip: "192.0.2.45", destination_ip: "198.51.100.12",
          destination_port: 22, connection_count: 180, failed_connections: 24,
          bytes_transferred: 4096, protocol: "TCP",
          description: "Synthetic SSH activity generated from the dashboard",
        }),
      });
      if (!response.ok) {
        const detail = await response.text();
        throw new Error(`API returned ${response.status}: ${detail.slice(0, 500)}`);
      }
      const created = await response.json();
      await refresh();
      setError(`Demo event created successfully (risk score: ${created.risk_score}/100).`);
    } catch (e) {
      setError(`Demo event failed: ${e.message}. Check that the backend is running at ${API}.`);
      setLoading(false);
    }
  }

  useEffect(() => {
    if (!token) return;
    let active = true;
    fetch(`${API}/api/auth/me`, { headers: { Authorization: `Bearer ${token}` } })
      .then(async response => {
        if (response.status === 401) throw new Error("session-expired");
        if (!response.ok) throw new Error("api-unavailable");
        const current = await response.json();
        if (active) {
          setUser(current);
          localStorage.setItem("sentinelx_user", JSON.stringify(current));
          refresh();
        }
      })
      .catch(error => {
        if (!active) return;
        if (error.message === "session-expired") {
          localStorage.removeItem("sentinelx_token");
          localStorage.removeItem("sentinelx_user");
          setToken("");
          setUser(null);
          setError("Your session expired. Please sign in again.");
        } else {
          setError("Cannot verify your saved session. Start the API and refresh; your sign-in has been preserved.");
        }
      });
    return () => { active = false; };
  }, [token]);
  function handleLogin(data) {
    localStorage.setItem("sentinelx_token",data.access_token);
    localStorage.setItem("sentinelx_user",JSON.stringify(data.user));
    setToken(data.access_token);setUser(data.user);
  }
  function logout() {
    localStorage.removeItem("sentinelx_token");localStorage.removeItem("sentinelx_user");
    setToken("");setUser(null);setSelectedAlert(null);
  }
  const chartData = useMemo(() => {
    const buckets = Array.from({ length: 7 }, (_, i) => ({ day: `T-${6 - i}`, alerts: 0 }));
    alerts.forEach((a, i) => { buckets[Math.max(0, 6 - i)].alerts += 1; });
    return buckets;
  }, [alerts]);
  const severityClass = (severity) => `severity ${severity}`;
  if (!token || !user) return <LoginGate onLogin={handleLogin}/>;

  return <div className="app-shell">
    <aside className="sidebar">
      <div className="brand"><div className="brand-mark"><Shield size={22}/></div><div><b>SentinelX</b><small>THREAT INTELLIGENCE</small></div></div>
      <div className="workspace-label">WORKSPACE</div>
      {navItems.map(({ label, icon: Icon }) => <button key={label} type="button" className={`nav-item ${activeTab === label ? "active" : ""}`} onClick={() => setActiveTab(label)}><Icon size={17}/> {label}{label === "Threat alerts" && <span className="nav-count">{alerts.length}</span>}</button>)}
      <div className="sidebar-bottom"><span className="status-dot"/> API workspace <small>Development mode</small></div>
    </aside>

    <main className="main-content">
      <header className="topbar"><div><span className="eyebrow">SECURITY OPERATIONS / {activeTab.toUpperCase()}</span><h1>{activeTab === "Overview" ? "Security overview" : activeTab}</h1></div>
        <div className="top-actions"><span className="live-label"><i/> {user.username} · {user.role}</span><button className="secondary-btn" onClick={refresh} disabled={loading}><RefreshCw size={15}/> Refresh</button><button className="secondary-btn" onClick={logout}>Sign out</button></div>
      </header>
      {error && <div className="error-banner"><AlertTriangle size={17}/>{error}</div>}
      <section className="welcome-row"><div><h2>Threat monitoring</h2><p>Monitor submitted events and investigate suspicious activity.</p></div>{user.role!=="viewer"&&<button className="primary-btn" onClick={generateDemo} disabled={loading}><Plus size={16}/> {loading ? "Working..." : "Generate demo event"}</button>}</section>
      {activeTab === "Overview" && <>
      <section className="stats-grid">
        <StatCard title="Total alerts" value={metrics.total_alerts} note="Events analyzed" icon={Siren}/>
        <StatCard title="Critical alerts" value={metrics.by_severity.critical} note="Immediate review recommended" icon={AlertTriangle} tone="red"/>
        <StatCard title="High risk" value={metrics.by_severity.high} note="Requires analyst investigation" icon={Activity} tone="orange"/>
        <StatCard title="Low risk" value={metrics.by_severity.low} note="Low scored events" icon={CircleCheck} tone="green"/>
      </section>
      <section className="content-grid">
        <article className="panel chart-panel"><div className="panel-heading"><div><h3>Alert activity</h3><p>Recent events in this API session</p></div><span className="panel-tag">RECENT EVENTS</span></div>
          <div className="chart-area"><ResponsiveContainer width="100%" height="100%"><AreaChart data={chartData}><defs><linearGradient id="alertFill" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="#5b8cff" stopOpacity={0.3}/><stop offset="95%" stopColor="#5b8cff" stopOpacity={0}/></linearGradient></defs><CartesianGrid stroke="#202b3e" vertical={false}/><XAxis dataKey="day" stroke="#68758b" tickLine={false} axisLine={false}/><YAxis stroke="#68758b" tickLine={false} axisLine={false} allowDecimals={false}/><Tooltip contentStyle={{background:"#111b2c",border:"1px solid #26354d",borderRadius:10,color:"#fff"}}/><Area type="monotone" dataKey="alerts" stroke="#6b98ff" strokeWidth={2.5} fill="url(#alertFill)"/></AreaChart></ResponsiveContainer></div>
        </article>
        <article className="panel distribution-panel"><div className="panel-heading"><div><h3>Severity distribution</h3><p>Current alert breakdown</p></div></div>
          {Object.entries(metrics.by_severity).map(([key, value]) => <div className="severity-row" key={key}><span className={severityClass(key)}>{key}</span><div className="bar-track"><div className={`bar-fill ${key}`} style={{width: `${metrics.total_alerts ? value / metrics.total_alerts * 100 : 0}%`}}/></div><b>{value}</b></div>)}
        </article>
      </section>
      <section className="panel alerts-panel"><div className="panel-heading"><div><h3>Recent security alerts</h3><p>Latest events processed by the detection service</p></div><span className="panel-tag">{alerts.length} RECORDS</span></div>
        <div className="table-wrap"><table><thead><tr><th>EVENT</th><th>SOURCE</th><th>DESTINATION</th><th>RISK</th><th>SEVERITY</th><th>TIME</th></tr></thead>
          <tbody>{alerts.length === 0 ? <tr><td colSpan="6" className="empty-state"><Wifi size={22}/><b>No alerts yet</b><span>Generate a synthetic demo event to see the workflow.</span></td></tr> : alerts.map(a => <tr key={a.id}><td><div className="event-name"><span className="event-icon"><ShieldAlert size={16}/></span><div><b>{a.description}</b><small>{a.detector}</small></div></div></td><td className="mono">{a.source_ip}</td><td className="mono">{a.destination_ip}:{a.destination_port}</td><td><b className="risk-number">{a.risk_score}</b><small className="muted"> / 100</small></td><td><span className={severityClass(a.severity)}>{a.severity}</span></td><td className="time-cell"><Clock3 size={13}/>{new Date(a.created_at).toLocaleTimeString()}</td></tr>)}</tbody>
        </table></div>
      </section>
      </>}
      {selectedAlert && <section className="panel alerts-panel"><div className="panel-heading"><div><h3>Alert investigation</h3><p>Selected alert details · {selectedAlert.id}</p></div><button className="secondary-btn" onClick={() => setSelectedAlert(null)}>Close details</button></div><div className="stats-grid"><StatCard title="Risk score" value={selectedAlert.risk_score} note={selectedAlert.severity} icon={ShieldAlert}/><StatCard title="Current status" value={(selectedAlert.status || "new").replace("_", " ")} note="Investigation lifecycle" icon={CircleCheck}/></div><p><b>Event:</b> {selectedAlert.description}</p><p><b>Source:</b> {selectedAlert.source_ip}　 <b>Destination:</b> {selectedAlert.destination_ip}:{selectedAlert.destination_port}</p><p><b>Detector:</b> {selectedAlert.detector}　 <b>Protocol:</b> {selectedAlert.protocol || "Unknown"}</p><p><b>Connections:</b> {selectedAlert.connection_count ?? "—"}　 <b>Failed:</b> {selectedAlert.failed_connections ?? "—"}　 <b>Bytes:</b> {(selectedAlert.bytes_transferred ?? 0).toLocaleString()}　 <b>Duration:</b> {selectedAlert.duration_seconds ?? 0}s</p><article className="panel"><div className="panel-heading"><div><h3>Why SentinelX flagged this event</h3><p>Detection evidence returned by the backend analysis engine</p></div><span className={severityClass(selectedAlert.severity)}>{selectedAlert.severity} risk</span></div>{Array.isArray(selectedAlert.reasons) && selectedAlert.reasons.length > 0 ? <ul>{selectedAlert.reasons.map((reason, index) => <li key={index}>{reason}</li>)}</ul> : <p>No detailed detection reasons were returned for this alert.</p>}<p className="muted">Risk score: {selectedAlert.risk_score}/100. This is a development detector score, not a guarantee that an event is malicious. Validate evidence before taking action.</p></article>{user.role!=="viewer"&&<div className="top-actions"><button className="secondary-btn" disabled={updatingAlert} onClick={() => updateAlertStatus(selectedAlert.id, "investigating")}>Mark investigating</button><button className="secondary-btn" disabled={updatingAlert} onClick={() => updateAlertStatus(selectedAlert.id, "resolved")}>Resolve</button><button className="secondary-btn" disabled={updatingAlert} onClick={() => updateAlertStatus(selectedAlert.id, "false_positive")}>False positive</button><button className="secondary-btn" disabled={updatingAlert} onClick={() => updateAlertStatus(selectedAlert.id, "new")}>Reopen</button></div>}</section>}
      {activeTab === "Threat alerts" && <section className="panel alerts-panel"><div className="panel-heading"><div><h3>Threat alert queue</h3><p>All alerts returned by the detection API. Use Refresh after generating a new event.</p></div><span className="panel-tag">{alerts.length} RECORDS</span></div><div className="table-wrap"><table><thead><tr><th>EVENT</th><th>SOURCE</th><th>DESTINATION</th><th>RISK</th><th>SEVERITY</th><th>TIME</th></tr></thead><tbody>{alerts.length === 0 ? <tr><td colSpan="6" className="empty-state">No alerts yet. Generate a demo event from Overview.</td></tr> : alerts.map(a => <tr key={a.id}><td><button className="secondary-btn" onClick={() => setSelectedAlert(a)}>{a.description || "View alert"}</button><small>{a.detector}</small></td><td className="mono">{a.source_ip}</td><td className="mono">{a.destination_ip}:{a.destination_port}</td><td><b className="risk-number">{a.risk_score}/100</b></td><td><span className={severityClass(a.severity)}>{a.severity}</span><small>{(a.status || "new").replace("_", " ")}</small></td><td>{new Date(a.created_at).toLocaleString()}</td></tr>)}</tbody></table></div></section>}
      {activeTab === "Network events" && <section className="panel alerts-panel"><div className="panel-heading"><div><h3>Network event records</h3><p>Network events currently represented by submitted and analyzed alerts.</p></div><span className="panel-tag">{alerts.length} EVENTS</span></div><div className="table-wrap"><table><thead><tr><th>SOURCE IP</th><th>DESTINATION IP</th><th>PORT</th><th>PROTOCOL</th><th>CONNECTIONS</th><th>DESCRIPTION</th></tr></thead><tbody>{alerts.length === 0 ? <tr><td colSpan="6" className="empty-state">No network events recorded yet.</td></tr> : alerts.map(a => <tr key={a.id}><td className="mono">{a.source_ip}</td><td className="mono">{a.destination_ip}</td><td>{a.destination_port}</td><td>{a.protocol || "—"}</td><td>{a.connection_count ?? "—"}</td><td>{a.description}</td></tr>)}</tbody></table></div></section>}
      {activeTab === "AI detection" && <section className="content-grid"><article className="panel"><div className="panel-heading"><div><h3>Detection engine</h3><p>Current SentinelX analysis pipeline</p></div></div><h2>Hybrid detection</h2><p>Rule-based detection is available as the fallback. If a trained model artifact is present, Random Forest classification and Isolation Forest anomaly scoring can contribute to the risk score.</p><div className="severity-row"><span>Rules engine</span><span className="severity low">Available</span></div><div className="severity-row"><span>Random Forest</span><span className="severity medium">Optional trained model</span></div><div className="severity-row"><span>Isolation Forest</span><span className="severity medium">Optional trained model</span></div></article><article className="panel"><div className="panel-heading"><div><h3>Detection summary</h3><p>Based on currently stored alerts</p></div></div><StatCard title="Analyzed alerts" value={metrics.total_alerts} note="Stored detection results" icon={BrainCircuit}/><p>Risk scores and severity labels are produced by the backend detector. SHAP TreeExplainer evidence is added when the optional SHAP package and compatible trained Random Forest artifact are available; otherwise the detector returns transparent evidence.</p></article></section>}
      {activeTab === "Data sources" && <section className="content-grid"><article className="panel"><div className="panel-heading"><div><h3>Available input</h3><p>Current development configuration</p></div></div><div className="severity-row"><span>Dashboard demo events</span><span className="severity low">Available</span></div><div className="severity-row"><span>REST API event submission</span><span className="severity low">Available</span></div><div className="severity-row"><span>CSV model training input</span><span className="severity medium">Manual preparation</span></div></article><article className="panel"><div className="panel-heading"><div><h3>Ingestion and roadmap</h3><p>Record-based endpoints are available; sensor deployment is not included.</p></div></div><p>CICIDS2017 CSV preparation adapter</p><p>Zeek conn.log JSON ingestion endpoint</p><p>Suricata eve.json ingestion endpoint</p><p>UNSW-NB15 preparation adapter available; managed production database migrations remain deployment work; PostgreSQL is configurable</p></article></section>}
      {["Incidents","Datasets","Reports","Audit log","User management"].includes(activeTab) && <PlatformWorkspace tab={activeTab} token={token} user={user} alerts={alerts}/>}
      <footer><span>SentinelX · Defensive security research project</span><span><span className="footer-dot"/> Transparent demo rules · Not production IDS</span></footer>
    </main>
  </div>;
}
