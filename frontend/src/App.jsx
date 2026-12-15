import React, { useEffect, useMemo, useState } from "react";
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
  const [alerts, setAlerts] = useState([]);
  const [metrics, setMetrics] = useState({ total_alerts: 0, by_severity: { low: 0, medium: 0, high: 0, critical: 0 } });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function refresh() {
    setLoading(true);
    try {
      const [a, m] = await Promise.all([fetch(`${API}/api/alerts`), fetch(`${API}/api/metrics`)]);
      if (!a.ok || !m.ok) throw new Error(`API request failed (alerts: ${a.status}, metrics: ${m.status})`);
      setAlerts(await a.json());
      setMetrics(await m.json());
      setError("");
    } catch {
      setError("Cannot reach the API. Start the FastAPI backend on port 8000.");
    } finally { setLoading(false); }
  }

  async function generateDemo() {
    setLoading(true);
    try {
      const response = await fetch(`${API}/api/events`, {
        method: "POST", headers: { "Content-Type": "application/json" },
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

  useEffect(() => { refresh(); }, []);
  const chartData = useMemo(() => {
    const buckets = Array.from({ length: 7 }, (_, i) => ({ day: `T-${6 - i}`, alerts: 0 }));
    alerts.forEach((a, i) => { buckets[Math.max(0, 6 - i)].alerts += 1; });
    return buckets;
  }, [alerts]);
  const severityClass = (severity) => `severity ${severity}`;

  return <div className="app-shell">
    <aside className="sidebar">
      <div className="brand"><div className="brand-mark"><Shield size={22}/></div><div><b>SentinelX</b><small>THREAT INTELLIGENCE</small></div></div>
      <div className="workspace-label">WORKSPACE</div>
      <div className="nav-item active"><Activity size={17}/> Overview</div>
      <div className="nav-item"><ShieldAlert size={17}/> Threat alerts <span className="nav-count">{alerts.length}</span></div>
      <div className="nav-item"><Network size={17}/> Network events</div>
      <div className="nav-item"><BrainCircuit size={17}/> AI detection</div>
      <div className="nav-item"><Database size={17}/> Data sources</div>
      <div className="sidebar-bottom"><span className="status-dot"/> API workspace <small>Development mode</small></div>
    </aside>

    <main className="main-content">
      <header className="topbar"><div><span className="eyebrow">SECURITY OPERATIONS / OVERVIEW</span><h1>Security overview</h1></div>
        <div className="top-actions"><span className="live-label"><i/> DEMO ENVIRONMENT</span><button className="secondary-btn" onClick={refresh} disabled={loading}><RefreshCw size={15}/> Refresh</button></div>
      </header>
      {error && <div className="error-banner"><AlertTriangle size={17}/>{error}</div>}
      <section className="welcome-row"><div><h2>Threat monitoring</h2><p>Monitor submitted events and investigate suspicious activity.</p></div><button className="primary-btn" onClick={generateDemo} disabled={loading}><Plus size={16}/> {loading ? "Working..." : "Generate demo event"}</button></section>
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
      <footer><span>SentinelX · Defensive security research project</span><span><span className="footer-dot"/> Transparent demo rules · Not production IDS</span></footer>
    </main>
  </div>;
}
