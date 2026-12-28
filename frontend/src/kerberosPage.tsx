import {useEffect,useState,type FormEvent} from "react";
import {useQuery} from "@tanstack/react-query";
import {api,type AuthState} from "./sysClient";

type Entry={principal:string;kvno:number;enctype:number;enctype_name:string;strong:boolean};
type Config={enabled:boolean;realm:string;auto_login:boolean;revision:number;active:boolean;service_principal:string;entries:Entry[];problems:string[]};

export function KerberosPage({state}:{state:AuthState}){
 const q=useQuery({queryKey:["kerberos-config"],queryFn:()=>api<Config>("/api/sys/kerberos")});
 const [form,setForm]=useState<Config|null>(null);
 const [busy,setBusy]=useState(false),[message,setMessage]=useState(""),[error,setError]=useState("");
 useEffect(()=>{if(q.data)setForm(q.data);},[q.data]);
 async function save(e:FormEvent){
  e.preventDefault();if(!form)return;setBusy(true);setError("");setMessage("");
  try{
   const next=await api<Config>("/api/sys/kerberos","PUT",{enabled:form.enabled,realm:form.realm,auto_login:form.auto_login,revision:form.revision},state.csrf);
   setForm(next);setMessage("Windows-Konfiguration gespeichert.");await q.refetch();
  }catch(e){setError(e instanceof Error?e.message:"Speichern fehlgeschlagen.");}
  finally{setBusy(false);}
 }
 if(!form)return <section className="sys-card">{q.error?<p role="alert" className="alert">{q.error.message}</p>:<p>Lädt…</p>}</section>;
 return <>
  <section className="sys-card"><h2>Kerberos (SPNEGO)</h2>
   <p>Für Domänen-PCs und Terminalserver. Es gelten dieselbe AD-Zugangsgruppe und dieselben Rollen wie bei der LDAP-Anmeldung. Lokale Konten mit Zwei-Faktor bleiben unabhängig.</p>
   <form className="form" onSubmit={save}>
    <label className="check"><input type="checkbox" checked={form.enabled} onChange={e=>setForm({...form,enabled:e.target.checked})}/> Windows-Anmeldung aktivieren</label>
    <label>Kerberos-Realm<input value={form.realm} placeholder="FIRMA.LOCAL" maxLength={253} onChange={e=>setForm({...form,realm:e.target.value.toUpperCase()})}/></label>
    <label className="check"><input type="checkbox" checked={form.auto_login} onChange={e=>setForm({...form,auto_login:e.target.checked})}/> Automatische Anmeldung versuchen</label>
    <button disabled={busy}>Speichern</button>
   </form>
   {error&&<p role="alert" className="alert">{error}</p>}{message&&<p role="status" className="success">{message}</p>}
  </section>
  <section className="sys-card"><div className="page-toolbar"><h2>Keytab-Status</h2><button className="secondary" disabled={busy||q.isFetching} onClick={()=>q.refetch()}>Status aktualisieren</button></div>
   <p role="status" className={q.data?.active?"success":""}>{q.data?.active?"Windows-Anmeldung eingerichtet":"Windows-Anmeldung nicht aktiv"}</p>
   <p>Erwarteter Dienstprinzipal: <code>{q.data?.service_principal||"Realm noch nicht gespeichert"}</code></p>
   <p>Die Datei wird ausschließlich als Docker-Secret auf dem Server bereitgestellt. Nur Metadaten werden angezeigt.</p>
   {q.data?.problems.length?<ul className="alert">{q.data.problems.map(p=><li key={p}>{p}</li>)}</ul>:null}
   {!!q.data?.entries.length&&<div className="table-scroll"><table><thead><tr><th>Dienstprinzipal</th><th>KVNO</th><th>Verschlüsselung</th><th>Prüfung</th></tr></thead><tbody>
    {q.data.entries.map((e,i)=><tr key={i}><td>{e.principal}</td><td>{e.kvno}</td><td>{e.enctype_name} ({e.enctype})</td><td>{e.strong?"AES":"Nicht zulässig"}</td></tr>)}
   </tbody></table></div>}
  </section>
 </>;
}
