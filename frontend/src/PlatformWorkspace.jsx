import React, { useEffect, useState } from "react";
import { FileUp, FileText, ClipboardList, Users, PlusCircle, Download, RefreshCw } from "lucide-react";
const API = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

export function LoginGate({onLogin}) {
  const [username,setUsername]=useState("");
  const [password,setPassword]=useState("");
  const [mode,setMode]=useState("login");
  const [setupRequired,setSetupRequired]=useState(false);
  const [setupChecked,setSetupChecked]=useState(false);
  const [error,setError]=useState("");
  const [busy,setBusy]=useState(false);
  useEffect(()=>{
    let active=true;
    fetch(API+"/api/auth/setup-status")
      .then(r=>r.ok?r.json():Promise.reject(new Error("setup status unavailable")))
      .then(data=>{if(active){setSetupRequired(Boolean(data.setup_required));if(data.setup_required)setMode("bootstrap");}})
      .catch(()=>{if(active)setSetupRequired(false);})
      .finally(()=>{if(active)setSetupChecked(true);});
    return ()=>{active=false;};
  },[]);
  async function submit(e){
    e.preventDefault();setBusy(true);setError("");
    try{
      const path=mode==="bootstrap"?"/api/auth/register":"/api/auth/login";
      const response=await fetch(API+path,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({username,password,role:"admin"})});
      const data=await response.json();
      if(!response.ok)throw new Error(data.detail||"Authentication failed");
      if(mode==="bootstrap")setSetupRequired(false);
      onLogin(data);
    }catch(err){setError(err.message)}finally{setBusy(false)}
  }
  return <main style={{minHeight:"100vh",display:"grid",placeItems:"center",padding:20,background:"#090f1d"}}>
    <form className="panel" onSubmit={submit} style={{width:"min(420px,100%)",padding:28}}>
      <h1 style={{marginTop:0}}>SentinelX</h1><p className="muted">Secure analyst workspace</p>
      <label>Username<input required minLength="3" value={username} onChange={e=>setUsername(e.target.value)} style={field}/></label>
      <label style={{display:"block",marginTop:14}}>Password<input required type="password" minLength="12" value={password} onChange={e=>setPassword(e.target.value)} style={field}/></label>
      {error&&<p className="error-banner">{error}</p>}
      <button className="primary-btn" disabled={busy} style={{marginTop:18,width:"100%",justifyContent:"center"}}>{busy?"Please wait":mode==="bootstrap"?"Create first admin":"Sign in"}</button>
      {setupRequired&&setupChecked&&<button type="button" className="secondary-btn" style={{marginTop:10,width:"100%",justifyContent:"center"}} onClick={()=>{setMode(mode==="login"?"bootstrap":"login");setError("")}}>{mode==="login"?"First-time setup: create initial admin":"Back to sign in"}</button>}
      <p className="muted">{setupRequired?"No administrator account exists yet. Create the initial administrator once.":"Sign in with an existing SentinelX account. New accounts can only be created by an administrator."} Passwords must contain at least 12 characters.</p>
    </form>
  </main>
}
const field={display:"block",width:"100%",marginTop:7,padding:11,borderRadius:7,border:"1px solid #293a54",background:"#0b1423",color:"#e8edf7"};
export default function PlatformWorkspace({tab,token,user,alerts=[]}) {
  const [incidents,setIncidents]=useState([]);
  const [datasets,setDatasets]=useState([]);
  const [audit,setAudit]=useState([]);
  const [users,setUsers]=useState([]);
  const adminCount=users.filter(u=>u.role==="admin").length;
  const [summary,setSummary]=useState(null);
  const [selectedIncident,setSelectedIncident]=useState(null);
  const [selectedAlertIds,setSelectedAlertIds]=useState([]);
  const [notes,setNotes]=useState([]);
  const [noteText,setNoteText]=useState("");
  const [newUsername,setNewUsername]=useState("");
  const [newPassword,setNewPassword]=useState("");
  const [newRole,setNewRole]=useState("analyst");
  const [title,setTitle]=useState("");
  const [description,setDescription]=useState("");
  const [severity,setSeverity]=useState("medium");
  const [message,setMessage]=useState("");
  const [busy,setBusy]=useState(false);
  const headers={Authorization:"Bearer "+token,"Content-Type":"application/json"};
  async function load(){
    setBusy(true);setMessage("");
    try{
      if(tab==="Incidents")setIncidents(await (await fetch(API+"/api/incidents",{headers})).json());
      if(tab==="Datasets")setDatasets(await (await fetch(API+"/api/datasets",{headers})).json());
      if(tab==="Audit log")setAudit(await (await fetch(API+"/api/audit",{headers})).json());
      if(tab==="User management")setUsers(await (await fetch(API+"/api/users",{headers})).json());
      if(tab==="Reports")setSummary(await (await fetch(API+"/api/reports/summary",{headers})).json());
    }catch(e){setMessage("Unable to load data: "+e.message)}finally{setBusy(false)}
  }
  useEffect(()=>{load()},[tab]);
  useEffect(()=>{
    if(!selectedIncident || tab!=="Incidents")return;
    fetch(API+"/api/incidents/"+selectedIncident.id+"/notes",{headers})
      .then(r=>r.ok?r.json():Promise.reject(new Error("Unable to load notes")))
      .then(setNotes).catch(e=>setMessage(e.message));
  },[selectedIncident,tab]);
  async function createIncident(e){
    e.preventDefault();setBusy(true);setMessage("");
    try{
      const r=await fetch(API+"/api/incidents",{method:"POST",headers,body:JSON.stringify({title,description,severity,alert_ids:selectedAlertIds})});
      const d=await r.json();if(!r.ok)throw new Error(d.detail||"Could not create incident");
      setTitle("");setDescription("");setSelectedAlertIds([]);setMessage("Incident created: "+d.id);load();
    }catch(e){setMessage(e.message)}finally{setBusy(false)}
  }
  async function upload(e){
    const file=e.target.files?.[0];if(!file)return;
    const form=new FormData();form.append("file",file);setBusy(true);setMessage("");
    try{
      const r=await fetch(API+"/api/datasets/upload",{method:"POST",headers:{Authorization:"Bearer "+token},body:form});
      const d=await r.json();if(!r.ok)throw new Error(typeof d.detail==="string"?d.detail:JSON.stringify(d.detail));
      setMessage("Dataset validated: "+d.rows_valid+" of "+d.rows_total+" rows are usable.");load();
    }catch(e){setMessage(e.message)}finally{setBusy(false);e.target.value=""}
  }
  async function trainRepository(){
    setBusy(true);setMessage("");
    try{
      const r=await fetch(API+"/api/datasets/train-repository",{method:"POST",headers});
      const d=await r.json();if(!r.ok)throw new Error(typeof d.detail==="string"?d.detail:JSON.stringify(d.detail));
      setMessage("Combined model trained from "+d.files.length+" repository CSV files. "+d.output);
    }catch(e){setMessage(e.message)}finally{setBusy(false)}
  }
  async function trainDataset(id){
    setBusy(true);setMessage("");
    try{
      const r=await fetch(API+"/api/datasets/"+id+"/train",{method:"POST",headers:{Authorization:"Bearer "+token}});
      const d=await r.json();if(!r.ok)throw new Error(typeof d.detail==="string"?d.detail:JSON.stringify(d.detail));
      setMessage("Training completed. "+d.output);load();
    }catch(e){setMessage(e.message)}finally{setBusy(false)}
  }
  async function updateIncidentStatus(id,status){
    try{
      const r=await fetch(API+"/api/incidents/"+id,{method:"PATCH",headers,body:JSON.stringify({status})});
      if(!r.ok)throw new Error((await r.text()).slice(0,200));
      load();
    }catch(e){setMessage(e.message)}
  }
  async function addNote(e){
    e.preventDefault();if(!selectedIncident)return;
    setBusy(true);
    try{
      const r=await fetch(API+"/api/incidents/"+selectedIncident.id+"/notes",{method:"POST",headers,body:JSON.stringify({note:noteText})});
      const d=await r.json();if(!r.ok)throw new Error(d.detail||"Unable to add note");
      setNoteText("");setNotes(await (await fetch(API+"/api/incidents/"+selectedIncident.id+"/notes",{headers})).json());
    }catch(e){setMessage(e.message)}finally{setBusy(false)}
  }
  async function createUser(e){
    e.preventDefault();setBusy(true);setMessage("");
    try{
      if(newRole==="admin"&&adminCount>=2)throw new Error("The maximum of two administrator accounts has been reached.");
      const r=await fetch(API+"/api/auth/register",{method:"POST",headers,body:JSON.stringify({username:newUsername,password:newPassword,role:newRole})});
      const d=await r.json();if(!r.ok)throw new Error(d.detail||"Unable to create user");
      setNewUsername("");setNewPassword("");setMessage("User created: "+d.user.username);load();
    }catch(e){setMessage(e.message)}finally{setBusy(false)}
  }
  async function changeRole(id,role){
    try{
      const r=await fetch(API+"/api/users/"+id,{method:"PATCH",headers,body:JSON.stringify({role})});
      if(!r.ok)throw new Error((await r.text()).slice(0,200));
      setMessage("User role updated.");load();
    }catch(e){setMessage(e.message)}
  }
  async function downloadReport(){
    setBusy(true);setMessage("");
    try{
      const r=await fetch(API+"/api/reports/summary.pdf",{headers:{Authorization:"Bearer "+token}});
      if(!r.ok)throw new Error((await r.text()).slice(0,250));
      const blob=await r.blob();const url=URL.createObjectURL(blob);const a=document.createElement("a");
      a.href=url;a.download="sentinelx-summary.pdf";a.click();URL.revokeObjectURL(url);
      setMessage("PDF report generated.");
    }catch(e){setMessage(e.message)}finally{setBusy(false)}
  }
  return <section className="panel alerts-panel">
    <div className="panel-heading"><div><h3>{tab}</h3><p>Authenticated workspace · signed in as {user.username} ({user.role})</p></div><button className="secondary-btn" onClick={load} disabled={busy}><RefreshCw size={14}/> Refresh</button></div>
    {message&&<div className="error-banner">{message}</div>}
    {tab==="Incidents"&&<>
      {user.role!=="viewer"&&<form onSubmit={createIncident} style={{display:"grid",gap:10,maxWidth:650,marginBottom:22}}>
        <h3>Create incident</h3><input required minLength="3" placeholder="Incident title" value={title} onChange={e=>setTitle(e.target.value)} style={field}/>
        <textarea placeholder="Description and investigation notes" value={description} onChange={e=>setDescription(e.target.value)} style={{...field,minHeight:80}}/>
        <select value={severity} onChange={e=>setSeverity(e.target.value)} style={field}><option>low</option><option>medium</option><option>high</option><option>critical</option></select>
        <div><b>Attach related alerts (optional)</b>{alerts.slice(0,30).map(a=><label key={a.id} style={{display:"block",fontSize:11,marginTop:6}}><input type="checkbox" checked={selectedAlertIds.includes(a.id)} onChange={e=>setSelectedAlertIds(old=>e.target.checked?[...old,a.id]:old.filter(id=>id!==a.id))}/> {a.severity.toUpperCase()} · {a.description.slice(0,90)}</label>)}</div>
        <button className="primary-btn" disabled={busy}><PlusCircle size={15}/> Create incident</button>
      </form>}
      <div className="table-wrap"><table><thead><tr><th>TITLE</th><th>SEVERITY</th><th>STATUS</th><th>CREATED</th></tr></thead><tbody>{incidents.map(i=><tr key={i.id}><td><button className="secondary-btn" onClick={()=>setSelectedIncident(i)}>{i.title}</button><small>{i.description}</small></td><td>{i.severity}</td><td>{user.role==="viewer"?i.status:<select value={i.status} onChange={e=>updateIncidentStatus(i.id,e.target.value)} style={{...field,width:140,padding:6}}><option value="open">Open</option><option value="investigating">Investigating</option><option value="contained">Contained</option><option value="resolved">Resolved</option><option value="closed">Closed</option></select>}</td><td>{new Date(i.created_at).toLocaleString()}</td></tr>)}{!incidents.length&&<tr><td colSpan="4">No incidents created yet.</td></tr>}</tbody></table></div>
      {selectedIncident&&<article className="panel" style={{marginTop:18}}><div className="panel-heading"><h3>{selectedIncident.title} · Investigation notes</h3><button className="secondary-btn" onClick={()=>setSelectedIncident(null)}>Close</button></div>{user.role!=="viewer"&&<form onSubmit={addNote}><textarea value={noteText} onChange={e=>setNoteText(e.target.value)} placeholder="Add analyst note..." required style={{...field,minHeight:70}}/><button className="primary-btn" disabled={busy} style={{marginTop:10}}>Add note</button></form>}{notes.map(n=><p key={n.id}><b>{n.username}</b> · {new Date(n.created_at).toLocaleString()}<br/>{n.note}</p>)}</article>}
    </>}
    {tab==="Datasets"&&<>
      <p>Upload a labelled CSV using the documented SentinelX model schema. Maximum 20 MB and 250,000 parsed rows. Upload validates and registers the dataset; it does not automatically train a model.</p>
      {user.role==="admin"&&<button className="primary-btn" onClick={trainRepository} disabled={busy} style={{margin:"8px 0 14px"}}>Train combined model from repository datasets</button>}
      {user.role!=="viewer"&&<label className="primary-btn" style={{cursor:"pointer",margin:"10px 0 20px"}}><FileUp size={15}/> Choose CSV<input type="file" accept=".csv,text/csv" onChange={upload} hidden/></label>}
      <div className="table-wrap"><table><thead><tr><th>FILE</th><th>ROWS</th><th>VALID</th><th>LABEL COUNTS</th><th>STATUS</th><th>ACTION</th></tr></thead><tbody>{datasets.map(d=><tr key={d.id}><td>{d.filename}</td><td>{d.rows_total}</td><td>{d.rows_valid}</td><td>{JSON.stringify(d.label_counts)}</td><td>{d.status}</td><td>{user.role==="admin"&&<button className="secondary-btn" disabled={busy||d.status==="trained"} onClick={()=>trainDataset(d.id)}>Train model</button>}</td></tr>)}{!datasets.length&&<tr><td colSpan="5">No datasets registered.</td></tr>}</tbody></table></div>
    </>}
    {tab==="Reports"&&<><p>Security summary from the current database.</p>{summary&&<div className="stats-grid"><div className="stat-card"><b>Total alerts</b><div className="stat-value">{summary.alerts_total}</div></div><div className="stat-card"><b>Incidents</b><div className="stat-value">{summary.incidents_total}</div></div><div className="stat-card"><b>Open incidents</b><div className="stat-value">{summary.incidents_open}</div></div><div className="stat-card"><b>Datasets</b><div className="stat-value">{summary.datasets_total}</div></div></div>}{user.role!=="viewer"&&<button className="primary-btn" onClick={downloadReport} disabled={busy}><Download size={15}/> Export security summary PDF</button>}</>}
    {tab==="Audit log"&&<div className="table-wrap"><table><thead><tr><th>TIME</th><th>USER</th><th>ACTION</th><th>RESOURCE</th><th>DETAILS</th></tr></thead><tbody>{audit.map(a=><tr key={a.id}><td>{new Date(a.created_at).toLocaleString()}</td><td>{a.username||"system"}</td><td>{a.action}</td><td>{a.resource_type} {a.resource_id||""}</td><td>{JSON.stringify(a.details)}</td></tr>)}{!audit.length&&<tr><td colSpan="5">No audit events.</td></tr>}</tbody></table></div>}
    {tab==="User management"&&<><form onSubmit={createUser} style={{display:"flex",gap:8,flexWrap:"wrap",marginBottom:18}}><input required minLength="3" placeholder="Username" value={newUsername} onChange={e=>setNewUsername(e.target.value)} style={field}/><input required minLength="12" type="password" placeholder="Temporary password (12+ chars)" value={newPassword} onChange={e=>setNewPassword(e.target.value)} style={field}/><select value={newRole} onChange={e=>setNewRole(e.target.value)} style={field}><option value="analyst">Analyst</option><option value="viewer">Viewer</option><option value="admin" disabled={adminCount>=2}>Admin (maximum 2)</option></select><button className="primary-btn" disabled={busy||(newRole==="admin"&&adminCount>=2)}>Create user</button></form><p className="muted">Administrator accounts: {adminCount}/2. Analyst and Viewer accounts are not limited by this policy.</p><div className="table-wrap"><table><thead><tr><th>USERNAME</th><th>ROLE</th><th>ACTIVE</th><th>CREATED</th></tr></thead><tbody>{users.map(u=><tr key={u.id}><td>{u.username}</td><td><select value={u.role} onChange={e=>changeRole(u.id,e.target.value)} style={field}><option value="admin" disabled={adminCount>=2&&u.role!=="admin"}>Admin</option><option value="analyst">Analyst</option><option value="viewer">Viewer</option></select></td><td>{u.is_active?"Yes":"No"}</td><td>{new Date(u.created_at).toLocaleString()}</td></tr>)}{!users.length&&<tr><td colSpan="4">No users.</td></tr>}</tbody></table></div></>}
  </section>
}
