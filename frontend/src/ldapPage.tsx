import {useState,type FormEvent} from "react";
import {useQuery,useQueryClient} from "@tanstack/react-query";
import {api,type AuthState,type User} from "./sysClient";

type LdapConfig={enabled:boolean;host:string;security:"ldaps"|"starttls";base_dn:string;bind_dn:string;access_group_dn:string;ca_certificates_pem:string;revision:number;has_bind_password:boolean};
type Result={server:string;tls_version:string|null;base_dn_found:boolean;group_found:boolean};
const message=(e:unknown)=>e instanceof Error?e.message:"Dienst derzeit nicht verfügbar.";

export function LdapPage({state}:{state:AuthState}){
 const q=useQuery({queryKey:["ldap"],queryFn:()=>api<LdapConfig>("/api/sys/ldap")});
 if(q.error)return <p className="alert" role="alert">{message(q.error)}</p>;
 if(!q.data)return <p role="status">Konfiguration wird geladen…</p>;
 return <LdapForm data={q.data} state={state}/>;
}
function LdapForm({data,state}:{data:LdapConfig;state:AuthState}){
 const [form,setForm]=useState(data),[password,setPassword]=useState(""),[remove,setRemove]=useState(false),[busy,setBusy]=useState(false),[error,setError]=useState(""),[success,setSuccess]=useState(""),[result,setResult]=useState<Result|null>(null);
 const client=useQueryClient();
 const update=<K extends keyof LdapConfig>(key:K,value:LdapConfig[K])=>{setForm(f=>({...f,[key]:value}));setResult(null);setSuccess("");};
 const {has_bind_password,...body}=form;
 const payload={...body,bind_password:remove?"":password||null};
 async function run(test:boolean){
   setError("");setSuccess("");setBusy(true);setResult(null);
   try{
     if(test){const r=await api<Result>("/api/sys/ldap/test","POST",payload,state.csrf);setResult(r);}
     else{const r=await api<LdapConfig>("/api/sys/ldap","PUT",payload,state.csrf);setPassword("");setRemove(false);setForm(r);client.setQueryData(["ldap"],r);setSuccess("Konfiguration gespeichert. AD-Sitzungen werden ungültig.");}
   }catch(e){setError(message(e));}finally{setBusy(false);}
 }
 return <div className="org-grid">
  <section className="sys-card"><h2>Active Directory / LDAP</h2>
   <p>Nur LDAPS oder STARTTLS mit zwingender Zertifikatsprüfung. Lokale Administratorkonten bleiben unabhängig nutzbar.</p>
   <form className="form" onSubmit={(e:FormEvent)=>{e.preventDefault();void run(false);}}>
    <label className="check"><input type="checkbox" checked={form.enabled} onChange={e=>update("enabled",e.target.checked)}/> AD-Anmeldung aktivieren</label>
    <label>Domänencontroller (DNS-Name)<input maxLength={253} placeholder="dc01.example.org" value={form.host} onChange={e=>update("host",e.target.value)}/></label>
    <label>Verbindungsart<select value={form.security} onChange={e=>update("security",e.target.value as LdapConfig["security"])}><option value="ldaps">LDAPS (TCP 636)</option><option value="starttls">STARTTLS (TCP 389)</option></select></label>
    <label>Base-DN<input maxLength={1024} value={form.base_dn} onChange={e=>update("base_dn",e.target.value)} placeholder="DC=example,DC=org"/></label>
    <label>Bind-DN (Dienstkonto, nur Leserechte)<input maxLength={1024} value={form.bind_dn} onChange={e=>update("bind_dn",e.target.value)}/></label>
    <label>Bind-Passwort<input type="password" autoComplete="new-password" value={password} maxLength={1024} disabled={remove} placeholder={has_bind_password?"Gespeichert – leer lassen zum Beibehalten":"Dienstkonto-Passwort"} onChange={e=>{setPassword(e.target.value);setResult(null);}}/></label>
    {has_bind_password&&<label className="check"><input type="checkbox" checked={remove} onChange={e=>{setRemove(e.target.checked);setPassword("");setResult(null);}}/> Gespeichertes Bind-Passwort entfernen</label>}
    <label>Zugangsgruppe (genau ein Gruppen-DN)<input maxLength={1024} value={form.access_group_dn} onChange={e=>update("access_group_dn",e.target.value)} placeholder="CN=Linkprotect,OU=Gruppen,DC=example,DC=org"/></label>
    <label>Optional: eigene CA-Zertifikate (PEM)<textarea rows={5} maxLength={65536} value={form.ca_certificates_pem} onChange={e=>update("ca_certificates_pem",e.target.value)}/></label>
    <div className="button-row"><button type="button" className="secondary" disabled={busy} onClick={()=>void run(true)}>Verbindung testen</button><button type="submit" disabled={busy}>{busy?"Bitte warten…":"Konfiguration speichern"}</button></div>
    {error&&<p role="alert" className="alert">{error}</p>}
    {success&&<p role="status" className="success">{success}</p>}
    {result&&<div className="success" role="status">Verbindung erfolgreich: {result.server} · {result.tls_version||"TLS"} · Base-DN und Zugangsgruppe gefunden.</div>}
   </form>
  </section>
  <section className="sys-card"><h2>Zugangsregeln</h2><ul><li>Einmalige Zuordnung über objectGUID, nicht den Namen.</li><li>Verschachtelte Mitglieder der Zugangsgruppe dürfen sich anmelden.</li><li>Neue Konten haben keine Rechte. Rechte bleiben in VAMIREO.linkprotect.</li><li>AD-Sitzungen werden alle 60 Sekunden abgefragt und serverseitig nach höchstens 15 Minuten beim nächsten Zugriff erneut geprüft.</li><li>Eine Konfigurationsänderung beendet bestehende AD-Sitzungen.</li><li>Benutzerpasswörter werden nicht gespeichert; Zertifikatsprüfung ist nicht abschaltbar.</li></ul><p>Für die Verbindung muss der Container den vertrauenswürdigen Domänencontroller erreichen können. Siehe Installationsanleitung.</p></section>
 </div>;
}
export function AdImport({state,users,onComplete}:{state:AuthState;users:User[];onComplete:()=>Promise<unknown>}){
 const [username,setUsername]=useState(""),[copy,setCopy]=useState(""),[busy,setBusy]=useState(false),[error,setError]=useState(""),[success,setSuccess]=useState("");
 async function run(e:FormEvent){e.preventDefault();setError("");setSuccess("");setBusy(true);try{const u=await api<User>("/api/sys/ldap/import","POST",{username,copy_from:copy||null},state.csrf);setUsername("");setCopy("");setSuccess(u.display_name+" wurde übernommen.");await onComplete();}catch(e){setError(message(e));}finally{setBusy(false);}}
 return <section className="sys-card"><h2>AD-Konto übernehmen</h2><form className="form grid-form" onSubmit={run}><label>AD-Benutzername<input value={username} required maxLength={64} onChange={e=>setUsername(e.target.value)}/></label><label>Fachliche Rolle übernehmen (optional)<select value={copy} onChange={e=>setCopy(e.target.value)}><option value="">Keine Rechte</option>{users.filter(u=>u.role==="reviewer"&&u.active).map(u=><option key={u.id} value={u.id}>{u.display_name} – Linkprüfung</option>)}</select></label><button disabled={busy}>AD-Konto übernehmen</button></form>{error&&<p role="alert" className="alert">{error}</p>}{success&&<p role="status" className="success">{success}</p>}</section>;
}
