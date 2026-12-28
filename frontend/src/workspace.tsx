import {useEffect,useState,useRef,type FormEvent,type ReactNode} from "react";
import {useQuery,useQueryClient} from "@tanstack/react-query";
import {api,ApiError,fmt,roleNames,type AuthState,type User,type Role,type Org,type RuleRole,type AuditRow,type WorkLink} from "./sysClient";
import {LdapPage,AdImport} from "./ldapPage";
import {KerberosPage} from "./kerberosPage";
import {BrandLogo,useBranding} from "./branding";
import {Icon,type IconName} from "./components/shell/Icon";
import {Disclosure} from "./components/shell/Disclosure";
import version from "../../VERSION?raw";
import changelog from "../../CHANGELOG.md?raw";
import userManual from "../../docs/BENUTZERHANDBUCH.md?raw";
import adminManual from "../../docs/ADMINISTRATION.md?raw";
import "./styles/tokens.css";
import "./workspace.css";

const errorText=(e:unknown)=>e instanceof Error?e.message:"Ein Fehler ist aufgetreten.";
const statusNames:Record<string,string>={review:"Prüfung erforderlich",requested:"Angefragt",approved:"Freigegeben",blocked:"Gesperrt"};
const eventNames:Record<string,string>={login_failed:"Anmeldung fehlgeschlagen",password_verified:"Passwort geprüft",password_changed:"Passwort geändert",mfa_failed:"2FA fehlgeschlagen",mfa_enrolled:"2FA eingerichtet",login_success:"Anmeldung erfolgreich",logout:"Abmeldung",user_created:"Benutzer angelegt",user_access_changed:"Zugriff geändert",organization_updated:"Organisation geändert",logo_changed:"Logo geändert",logo_reset:"Logo zurückgesetzt",bootstrap_admin:"Erstadministration angelegt",ldap_config_updated:"AD-Konfiguration geändert",ldap_test_success:"AD-Verbindung erfolgreich",ldap_test_failed:"AD-Verbindung fehlgeschlagen",ldap_unavailable:"AD nicht verfügbar",ad_user_created:"AD-Konto angelegt",ad_user_imported:"AD-Konto übernommen",ad_user_converted:"Auf AD umgestellt",ad_session_revoked:"AD-Sitzung widerrufen",ad_session_unverified:"AD-Sitzung nicht verifizierbar",windows_config_updated:"Windows-Konfiguration geändert",windows_login_success:"Windows-Anmeldung erfolgreich",windows_login_failed:"Windows-Anmeldung fehlgeschlagen",windows_session_revoked:"Windows-Sitzung widerrufen",ldap_login_success:"LDAP-Anmeldung erfolgreich",ldap_login_failed:"LDAP-Anmeldung fehlgeschlagen",local_login_success:"Lokale Anmeldung erfolgreich",local_login_failed:"Lokale Anmeldung fehlgeschlagen"};
type Page="users"|"roles"|"organization"|"audit"|"links"|"info"|"changelog"|"handbook"|"settings"|"ldap"|"kerberos";
type NavEntry={id:Page;label:string;icon:IconName};
type NavGroup={id:string;label:string;icon:IconName;items:NavEntry[]};
const sysNav:NavGroup[]=[
 {id:"users",label:"Benutzer und Rechte",icon:"users",items:[{id:"users",label:"Benutzer",icon:"users"},{id:"roles",label:"Rollen und Rechte",icon:"shield"}]},
 {id:"org",label:"Organisation",icon:"home",items:[{id:"organization",label:"Organisation",icon:"home"}]},
 {id:"connections",label:"Anbindungen",icon:"system",items:[{id:"ldap",label:"AD / LDAP",icon:"system"},{id:"kerberos",label:"Windows-Anmeldung",icon:"shield"}]},
 {id:"system",label:"System",icon:"system",items:[{id:"audit",label:"Audit-Protokoll",icon:"shield"}]},
];
const infoNav:NavGroup={id:"info",label:"Info",icon:"info",items:[{id:"info",label:"Software-Info",icon:"info"},{id:"changelog",label:"Changelog",icon:"applications"},{id:"handbook",label:"Handbuch",icon:"applications"}]};
const workNav:NavGroup[]=[{id:"work",label:"Linkschutz",icon:"shield",items:[{id:"links",label:"Links und Freigaben",icon:"shield"}]}];
const labels:Record<Page,string>={users:"Benutzer",roles:"Rollen und Rechte",organization:"Organisation",audit:"Audit-Protokoll",links:"Links und Freigaben",info:"Software-Info",changelog:"Changelog",handbook:"Handbuch",settings:"Benutzereinstellungen",ldap:"AD / LDAP",kerberos:"Windows-Anmeldung"};
const fmtRole=(role:Role)=>roleNames[role]||"Keine Rechte";

export default function Workspace(){
 const [state,setState]=useState<AuthState|null>(null);
 const [ready,setReady]=useState(false);
 const [fatal,setFatal]=useState("");
 const [recovery,setRecovery]=useState<string[]|null>(null);
 const client=useQueryClient();
 const bootstrap=()=>{setFatal("");api<AuthState>("/api/auth/session").then(setState).catch(e=>{if(!(e instanceof ApiError)||e.status!==401)setFatal(errorText(e));}).finally(()=>setReady(true));};
 useEffect(()=>{bootstrap();const expire=()=>{client.clear();setState(null);setRecovery(null);};window.addEventListener("lp-session-expired",expire);return()=>window.removeEventListener("lp-session-expired",expire);},[]);
 // AD revalidation poll: server does not extend idle time, and all protected requests check independently.
 useEffect(()=>{
   if(state?.stage!=="active"||state.user.source!=="ad")return;
   let cancelled=false;
   const check=()=>api<AuthState>("/api/auth/session?check=true").then(next=>{if(!cancelled)setState(next);}).catch(e=>{
     if(!cancelled&&e instanceof ApiError&&e.status===401){client.clear();setState(null);setRecovery(null);}
   });
   const timer=window.setInterval(check,60000);
   return()=>{cancelled=true;window.clearInterval(timer);};
 },[state?.user.id,state?.stage,state?.user.source]);
 const change=(x:AuthState)=>{
   if(x.recovery_codes){setRecovery(x.recovery_codes);const {recovery_codes,...rest}=x;setState(rest);}
   else setState(x);
 };
 async function logout(){
   if(state){
     try{await api("/api/auth/logout","POST",undefined,state.csrf);}
     catch(e){if(!(e instanceof ApiError)||e.status!==401){throw e;}}
   }
   sessionStorage.setItem("lp-skip-windows","1");client.clear();setState(null);setRecovery(null);
 }
 if(!ready)return <div className="auth-page"><p role="status">Sitzung wird geprüft…</p></div>;
 if(fatal)return <div className="auth-page"><section className="auth-card"><h1>Verbindung nicht verfügbar</h1><p role="alert">{fatal}</p><button onClick={()=>{setReady(false);bootstrap();}}>Erneut versuchen</button></section></div>;
 if(recovery)return <Recovery codes={recovery} onDone={()=>setRecovery(null)}/>;
 if(!state||state.stage!=="active")return <AuthPanel state={state} onState={change} onLogout={logout}/>;
 return <Authenticated state={state} onLogout={logout} onState={change}/>;
}
function AuthFrame({children}:{children:ReactNode}){
 const {data}=useBranding();
 return <div className="auth-page"><header className="auth-header"><BrandLogo className="brand-thumb"/><span>{data?.name||"VAMIREO.linkprotect"}</span></header>
   <main className="auth-main"><section className="auth-card">{children}</section></main>
   <footer>VAMIREO.linkprotect {version.trim()} · Entwicklungsstand · nicht produktionsbereit</footer></div>;
}
function Recovery({codes,onDone}:{codes:string[];onDone:()=>void}){
 const [saved,setSaved]=useState(false);
 return <AuthFrame><h1>Wiederherstellungscodes</h1><p>Diese zehn Codes werden nur jetzt angezeigt. Bewahren Sie sie sicher getrennt vom Passwort auf. Jeder Code funktioniert einmal.</p><div className="codes">{codes.map(c=><code key={c}>{c}</code>)}</div><label className="check"><input type="checkbox" checked={saved} onChange={e=>setSaved(e.target.checked)}/> Ich habe die Codes sicher verwahrt.</label><button disabled={!saved} onClick={onDone}>Weiter zur Anwendung</button></AuthFrame>;
}
function AuthPanel({state,onState,onLogout}:{state:AuthState|null;onState:(s:AuthState)=>void;onLogout:()=>Promise<void>}){
 const [username,setUsername]=useState("");const [password,setPassword]=useState("");const [nextPassword,setNextPassword]=useState("");const [repeat,setRepeat]=useState("");const [code,setCode]=useState("");
 const [secret,setSecret]=useState("");const [busy,setBusy]=useState(false);const [error,setError]=useState("");
 const stage=state?.stage||"login";
 const windows=useQuery({queryKey:["windows-status"],queryFn:()=>api<{enabled:boolean;auto_login:boolean}>("/api/auth/windows/status"),enabled:stage==="login"});
 const autoAttempted=useRef(false);
 const windowsRequest=useRef<AbortController|null>(null);
 async function windowsLogin(){
   if(windowsRequest.current)return;
   setError("");setBusy(true);
   const request=new AbortController();windowsRequest.current=request;
   const timer=window.setTimeout(()=>request.abort(),8000);
   try{
     const result=await api<AuthState>("/api/auth/windows","POST",undefined,undefined,request.signal);
     if(!request.signal.aborted)onState(result);
   }catch{if(!request.signal.aborted)setError("Windows-Anmeldung fehlgeschlagen. Bitte normal anmelden.");
           else setError("Windows-Anmeldung nicht verfügbar. Bitte normal anmelden.");}
   finally{window.clearTimeout(timer);windowsRequest.current=null;setBusy(false);}
 }
 useEffect(()=>{
   if(stage==="login"&&windows.data?.enabled&&windows.data.auto_login&&!busy&&!autoAttempted.current&&!sessionStorage.getItem("lp-skip-windows")){
     autoAttempted.current=true;void windowsLogin();
   }
 },[stage,windows.data,busy]);

 useEffect(()=>{setPassword("");setNextPassword("");setRepeat("");setCode("");setSecret("");setError("");},[stage]);
 async function action(e:FormEvent){
   e.preventDefault();autoAttempted.current=true;setError("");setBusy(true);
   try{
     if(stage==="login") onState(await api<AuthState>("/api/auth/login","POST",{username,password}));
     else if(stage==="password_change"){
       if(nextPassword!==repeat)throw Error("Die neuen Passwörter stimmen nicht überein.");
       onState(await api<AuthState>("/api/auth/password","POST",{current:password,password:nextPassword},state!.csrf));
     }else if(stage==="mfa_setup") onState(await api<AuthState>("/api/auth/mfa/confirm","POST",{code},state!.csrf));
     else onState(await api<AuthState>("/api/auth/mfa/verify","POST",{code},state!.csrf));
   }catch(e){setError(errorText(e));}finally{setBusy(false);}
 }
 async function startSetup(){
   setBusy(true);setError("");try{const d=await api<{manual_key:string}>("/api/auth/mfa/setup","POST",undefined,state!.csrf);setSecret(d.manual_key);}catch(e){setError(errorText(e));}finally{setBusy(false);}
 }
 return <AuthFrame><div className="auth-icon"><Icon name="shield" size={30}/></div>
  <h1>{stage==="login"?"Anmelden":stage==="password_change"?"Passwort ändern":stage==="mfa_setup"?"Zwei-Faktor einrichten":"Zwei-Faktor bestätigen"}</h1>
  <p>{stage==="login"?"Melden Sie sich mit Ihrem AD- oder lokalen Konto an.":stage==="password_change"?"Legen Sie vor der ersten Nutzung ein eigenes Passwort fest.":stage==="mfa_setup"?"Richten Sie eine Authenticator-App ein. Die Anmeldung ist erst danach vollständig.":"Geben Sie einen aktuellen Authenticator- oder einen Wiederherstellungscode ein."}</p>
  {stage==="mfa_setup"&&!secret?<button disabled={busy} onClick={startSetup}>Einrichtung starten</button>:<form className="form" onSubmit={action}>
   {stage==="login"&&<label>Benutzername<input autoComplete="username" required maxLength={64} value={username} onChange={e=>setUsername(e.target.value)}/></label>}
   {(stage==="login"||stage==="password_change")&&<label>{stage==="login"?"Passwort":"Aktuelles Passwort"}<input type="password" autoComplete="current-password" required maxLength={256} value={password} onChange={e=>setPassword(e.target.value)}/></label>}
   {stage==="password_change"&&<><label>Neues Passwort<input type="password" autoComplete="new-password" minLength={12} required value={nextPassword} onChange={e=>setNextPassword(e.target.value)}/></label><label>Neues Passwort wiederholen<input type="password" autoComplete="new-password" minLength={12} required value={repeat} onChange={e=>setRepeat(e.target.value)}/></label></>}
   {stage==="mfa_setup"&&secret&&<div className="mfa-setup"><img src="/api/auth/mfa/qr" alt="QR-Code zur Einrichtung der Authenticator-App"/><p>Alternativ Einrichtungsschlüssel:</p><code>{secret}</code></div>}
   {(stage==="mfa_setup"||stage==="mfa_verify")&&<label>Einmalcode{stage==="mfa_verify"?" oder Wiederherstellungscode":""}<input autoComplete="one-time-code" inputMode={stage==="mfa_setup"?"numeric":"text"} required maxLength={64} value={code} onChange={e=>setCode(e.target.value)}/></label>}
   <button type="submit" disabled={busy}>{busy?"Bitte warten…":stage==="login"?"Anmelden":"Bestätigen"}</button>
  </form>}
  {stage==="login"&&windows.data?.enabled&&<button className="secondary" disabled={busy} onClick={()=>{autoAttempted.current=true;void windowsLogin();}}>Mit Windows-Anmeldung anmelden</button>}
  {error&&<p role="alert" className="alert">{error}</p>}
  {state&&<button className="secondary" disabled={busy} onClick={()=>onLogout().catch(e=>setError(errorText(e)))}>Anmeldung abbrechen</button>}
 </AuthFrame>;
}
function Authenticated({state,onLogout,onState}:{state:AuthState;onLogout:()=>Promise<void>;onState:(s:AuthState)=>void}){
 const role=state.user.role,sys=role==="sys_admin"&&state.user.source==="local",review=role==="reviewer";
 const [page,setPage]=useState<Page>(sys?"users":review?"links":"info");
 const [groups,setGroups]=useState<string[]>(sys?["users","org","connections","system","info"]:["work","info"]);
 const [collapsed,setCollapsed]=useState(false);
 const [drawer,setDrawer]=useState(false);
 const [error,setError]=useState("");
 const [theme,setTheme]=useState<"auto"|"light"|"dark">(()=>{const t=localStorage.getItem("lp-theme");return t==="light"||t==="dark"?t:"auto";});
 const {data:org}=useBranding();
 useEffect(()=>{const media=matchMedia("(prefers-color-scheme: dark)");const apply=()=>document.documentElement.dataset.theme=theme==="auto"?(media.matches?"dark":"light"):theme;apply();localStorage.setItem("lp-theme",theme);media.addEventListener("change",apply);return()=>{media.removeEventListener("change",apply);delete document.documentElement.dataset.theme;};},[theme]);
 const nav= sys?[...sysNav,infoNav]:review?[...workNav,infoNav]:[infoNav];
 const selectPage=(p:Page)=>{setPage(p);setDrawer(false);setError("");};
 const initials=state.user.display_name.split(/\s+/).slice(0,2).map(s=>s[0]?.toUpperCase()).join("");
 const logout=()=>onLogout().catch(e=>setError(errorText(e)));
 return <div className={"workspace "+(collapsed?"nav-collapsed":"")}>
  <header className="app-topbar">
    <button className="icon-btn mobile-menu" aria-label="Navigation öffnen" aria-expanded={drawer} onClick={()=>setDrawer(!drawer)}><Icon name="menu"/></button>
    <button className="brand-home" onClick={()=>selectPage(sys?"users":review?"links":"info")} aria-label="Startseite"><BrandLogo className="brand-thumb"/><span className="brand-name"><b>VAMIREO.linkprotect</b>{org?.name&&<small>{org.name}</small>}</span></button>
    <div className="topbar-actions"><button className="icon-btn" title="Benutzereinstellungen" aria-label="Benutzereinstellungen" onClick={()=>selectPage("settings")}><Icon name="gear"/></button>
     <Disclosure buttonClass="avatar" buttonLabel="Profilmenü" button={<>{initials||"?"}</>} panelLabel="Profilmenü">{close=><><strong>{state.user.display_name}</strong><small>{state.auth_method==="kerberos"?"Windows-Anmeldung":state.user.source==="ad"?"AD-Konto":"Lokales Konto"} · {fmtRole(role)}</small><button className="secondary" onClick={()=>{selectPage("settings");close();}}>Benutzereinstellungen</button><button className="secondary" onClick={()=>{selectPage("info");close();}}>Info und Handbuch</button><button className="secondary" onClick={logout}>Abmelden</button></>}</Disclosure></div>
  </header>
  {drawer&&<button className="nav-overlay" aria-label="Navigation schließen" onClick={()=>setDrawer(false)}/>}
  <aside className={"app-sidebar "+(drawer?"drawer-open":"")}>
   <nav aria-label="Hauptnavigation">
   <div className="nav-tabs">{review&&<button className="nav-tab active" onClick={()=>selectPage("links")}>linkprotect</button>}{sys&&<button className="nav-tab active" onClick={()=>selectPage("users")}>sys</button>}{!review&&!sys&&<span>Info</span>}</div>
   {nav.map(g=><div className="nav-group" key={g.id}><button className="group-toggle" aria-expanded={groups.includes(g.id)} onClick={()=>setGroups(groups.includes(g.id)?groups.filter(x=>x!==g.id):[...groups,g.id])}><Icon name={g.icon}/><span>{g.label}</span><Icon name={groups.includes(g.id)?"chevronDown":"chevronRight"} size={16}/></button>{(groups.includes(g.id)||collapsed)&&<div className="nav-items">{g.items.map(it=><button key={it.id} title={it.label} onClick={()=>selectPage(it.id)} aria-current={page===it.id?"page":undefined} className={page===it.id?"selected":""}><Icon name={it.icon} size={17}/><span>{it.label}</span></button>)}</div>}</div>)}
   </nav>
   <button className="nav-bottom" title={collapsed?"Navigation ausklappen":"Navigation einklappen"} onClick={()=>setCollapsed(!collapsed)}><Icon name="menu"/><span>Navigation einklappen</span></button>
  </aside>
  <main className="workspace-main"><div className="breadcrumb">{sys?"Sys":review?"Linkprotect":"VAMIREO"} / {labels[page]}</div><h1>{labels[page]}</h1>{error&&<div className="alert" role="alert">{error}</div>}
   {page==="users"&&sys&&<Users state={state}/>}
   {page==="roles"&&sys&&<Roles/>}
   {page==="organization"&&sys&&<Organization state={state}/>}
   {page==="ldap"&&sys&&<LdapPage state={state}/>}
   {page==="kerberos"&&sys&&<KerberosPage state={state}/>}
   {page==="audit"&&sys&&<Audit/>}
   {page==="links"&&review&&<Links state={state}/>}
   {page==="info"&&<Info onPage={selectPage}/>}
   {page==="changelog"&&<Doc text={changelog}/>}
   {page==="handbook"&&<Doc text={sys?adminManual:userManual}/>}
   {page==="settings"&&<SettingsPanel state={state} theme={theme} setTheme={setTheme} onState={onState}/>}
  </main>
 </div>;
}
function ErrorBox({error}:{error:unknown}){return error?<p className="alert" role="alert">{errorText(error)}</p>:null;}
function Users({state}:{state:AuthState}){
 const q=useQuery({queryKey:["users"],queryFn:()=>api<User[]>("/api/sys/users")});const client=useQueryClient();
 const [show,setShow]=useState(false);const [username,setUsername]=useState("");const [display,setDisplay]=useState("");const [password,setPassword]=useState("");const [error,setError]=useState("");const [busy,setBusy]=useState(false);
 async function create(e:FormEvent){e.preventDefault();setError("");setBusy(true);try{await api("/api/sys/users","POST",{username,display_name:display,password},state.csrf);setShow(false);setUsername("");setDisplay("");setPassword("");await client.invalidateQueries({queryKey:["users"]});}catch(e){setError(errorText(e));}finally{setBusy(false);}}
 return <><div className="page-toolbar"><p>Lokale und AD-Konten verwalten. Neue Konten besitzen zunächst keine Rechte.</p><button onClick={()=>setShow(!show)}>{show?"Schließen":"Benutzer anlegen"}</button></div>
 {show&&<section className="sys-card"><h2>Neuer Benutzer</h2><form className="form grid-form" onSubmit={create}><label>Benutzername<input required minLength={3} maxLength={64} value={username} onChange={e=>setUsername(e.target.value)}/></label><label>Anzeigename<input required maxLength={128} value={display} onChange={e=>setDisplay(e.target.value)}/></label><label>Einmaliges Startpasswort<input type="password" autoComplete="new-password" required minLength={12} maxLength={256} value={password} onChange={e=>setPassword(e.target.value)}/></label><button disabled={busy}>Konto anlegen</button></form>{error&&<p role="alert" className="alert">{error}</p>}</section>}
 <AdImport state={state} users={q.data||[]} onComplete={()=>client.invalidateQueries({queryKey:["users"]})}/>
 <section className="sys-card"><h2>Benutzerkonten</h2><ErrorBox error={q.error}/>{q.isPending?<p>Lädt…</p>:<div className="table-scroll"><table><thead><tr><th>Benutzer</th><th>Anmeldeart</th><th>2FA</th><th>Rolle</th><th>Aktiv</th><th>Aktion</th></tr></thead><tbody>{q.data?.map(u=><UserRow key={u.id+u.role+u.active+u.source} user={u} state={state} refresh={()=>client.invalidateQueries({queryKey:["users"]})}/>)}</tbody></table>{q.data?.length===0&&<p>Keine Konten vorhanden.</p>}</div>}</section></>;
}
function UserRow({user,state,refresh}:{user:User;state:AuthState;refresh:()=>Promise<unknown>}){
 const [role,setRole]=useState(user.role),[active,setActive]=useState(user.active),[error,setError]=useState(""),[busy,setBusy]=useState(false);
 const self=user.id===state.user.id;const [confirm,setConfirm]=useState(false);const [confirmName,setConfirmName]=useState("");
 async function convert(){setBusy(true);setError("");try{await api("/api/sys/users/"+user.id+"/convert-ad","POST",{confirm_username:confirmName},state.csrf);await refresh();}catch(e){setError(errorText(e));}finally{setBusy(false);}}
 async function save(){setBusy(true);setError("");try{await api("/api/sys/users/"+user.id,"PUT",{role,active},state.csrf);await refresh();}catch(e){setError(errorText(e));}finally{setBusy(false);}}
 return <tr><td><strong>{user.display_name}</strong><small>{user.username}</small>{self&&<small>Eigenes Konto</small>}</td><td>{user.source==="local"?"Lokal":"AD"}</td><td>{user.source==="ad"?"AD":user.mfa?"Eingerichtet":"Ausstehend"}</td><td><select aria-label={"Rolle für "+user.username} value={role} disabled={self||busy} onChange={e=>setRole(e.target.value as Role)}>{Object.entries(roleNames).filter(([v])=>user.source==="local"||v!=="sys_admin").map(([v,l])=><option key={v} value={v}>{l}</option>)}</select></td><td><input aria-label={"Aktiv: "+user.username} type="checkbox" checked={active} disabled={self||busy} onChange={e=>setActive(e.target.checked)}/></td><td><button className="small" disabled={self||busy||(role===user.role&&active===user.active)} onClick={save}>Speichern</button>{!self&&user.source==="local"&&user.role!=="sys_admin"&&<><button className="secondary small" onClick={()=>setConfirm(!confirm)} disabled={busy}>Auf AD umstellen</button>{confirm&&<div className="form"><p>Lokales Passwort, 2FA und bisherige Rechte werden entfernt.</p><label>Benutzername bestätigen<input value={confirmName} onChange={e=>setConfirmName(e.target.value)}/></label><button disabled={busy||confirmName!==user.username} onClick={()=>void convert()}>Umstellung bestätigen</button></div>}</>}{error&&<span role="alert" className="alert">{error}</span>}</td></tr>;
}
function Roles(){
 const q=useQuery({queryKey:["roles"],queryFn:()=>api<RuleRole[]>("/api/sys/roles")});
 const permissions:Record<string,string>={"sys.users.read":"Benutzer ansehen","sys.users.write":"Benutzer verwalten","sys.organization.read":"Organisation ansehen","sys.organization.write":"Organisation ändern","sys.audit.read":"Sys-Audit ansehen","sys.ldap.read":"AD-Konfiguration ansehen","sys.ldap.write":"AD-Konfiguration verwalten","sys.kerberos.read":"Windows-Konfiguration ansehen","sys.kerberos.write":"Windows-Konfiguration verwalten","link.read":"Links prüfen","link.decide":"Links freigeben oder sperren"};
 return <><p>Die integrierten Rollen sind strikt getrennt. Benutzerrechte werden unter Benutzer zugewiesen.</p><ErrorBox error={q.error}/><div className="role-grid">{q.data?.map(r=><section className="sys-card" key={r.id}><h2>{r.label}</h2>{r.permissions.length?<ul>{r.permissions.map(p=><li key={p}>{permissions[p]||p}</li>)}</ul>:<p>Keine fachlichen oder administrativen Rechte.</p>}</section>)}</div></>;
}
function Organization({state}:{state:AuthState}){
 const q=useQuery({queryKey:["org"],queryFn:()=>api<Org>("/api/sys/organization")});
 return <><ErrorBox error={q.error}/>{q.data?<OrgEdit state={state} data={q.data}/>:<p>Lädt…</p>}</>;
}
function OrgEdit({state,data}:{state:AuthState;data:Org}){
 const [form,setForm]=useState(data);const [file,setFile]=useState<File|null>(null);const [preview,setPreview]=useState("");const [busy,setBusy]=useState(false);const [error,setError]=useState("");const [message,setMessage]=useState("");const client=useQueryClient();
 useEffect(()=>{setForm(data);},[data]);
 useEffect(()=>{if(!file){setPreview("");return;}const url=URL.createObjectURL(file);setPreview(url);return()=>URL.revokeObjectURL(url);},[file]);
 const fields:{key:keyof Omit<Org,"has_logo">;label:string;type?:string}[]=[{key:"name",label:"Name der Organisation"},{key:"short_name",label:"Kurzname"},{key:"address",label:"Anschrift"},{key:"phone",label:"Telefon",type:"tel"},{key:"email",label:"E-Mail",type:"email"},{key:"website",label:"Website",type:"url"}];
 async function run(task:()=>Promise<unknown>,text:string){setBusy(true);setError("");setMessage("");try{await task();await client.invalidateQueries({queryKey:["org"]});await client.invalidateQueries({queryKey:["branding"]});setFile(null);setMessage(text);}catch(e){setError(errorText(e));}finally{setBusy(false);}}
 return <div className="org-grid"><section className="sys-card"><h2>Stammdaten</h2><form className="form" onSubmit={e=>{e.preventDefault();void run(()=>api("/api/sys/organization","PUT",form,state.csrf),"Stammdaten gespeichert.");}}>{fields.map(f=><label key={f.key}>{f.label}<input type={f.type||"text"} value={form[f.key]} onChange={e=>setForm({...form,[f.key]:e.target.value})}/></label>)}<button disabled={busy}>Speichern</button></form></section>
 <section className="sys-card logo-card"><h2>Organisationslogo</h2><div className="logo-preview">{preview?<img src={preview} alt="Vorschau des ausgewählten Logos"/>:<BrandLogo className="org-logo"/>}</div><p>PNG, JPEG oder WEBP, maximal 1 MB. Jede Datei wird vor dem Speichern auf Schadsoftware geprüft.</p><label>Datei auswählen<input type="file" accept="image/png,image/jpeg,image/webp" onChange={e=>{const f=e.target.files?.[0];if(f&&f.size>1024*1024){setError("Maximal 1 MB.");setFile(null);}else{setError("");setFile(f||null);}}}/></label><div className="form"><button disabled={busy||!file} onClick={()=>run(()=>api("/api/sys/organization/logo","PUT",file,state.csrf),"Logo gespeichert.")}>Logo übernehmen</button><button className="secondary" disabled={busy||!data.has_logo} onClick={()=>run(()=>api("/api/sys/organization/logo","DELETE",undefined,state.csrf),"Standardlogo wiederhergestellt.")}>Auf Produktlogo zurücksetzen</button></div>{error&&<p role="alert" className="alert">{error}</p>}{message&&<p role="status" className="success">{message}</p>}</section></div>;
}
function Audit(){
 const q=useQuery({queryKey:["audit"],queryFn:()=>api<AuditRow[]>("/api/sys/audit")});const [filter,setFilter]=useState("");
 const filtered=q.data?.filter(r=>(eventNames[r.event]||r.event).toLowerCase().includes(filter.toLowerCase()));
 return <section className="sys-card"><p>Systemereignisse. Fachliche Linkdaten sind hier nicht sichtbar.</p><label>Aktion filtern<input value={filter} onChange={e=>setFilter(e.target.value)} placeholder="z. B. Anmeldung"/></label><ErrorBox error={q.error}/><div className="table-scroll"><table><thead><tr><th>Zeitpunkt</th><th>Aktion</th><th>Objektkennung</th><th>Akteur</th></tr></thead><tbody>{filtered?.map(r=><tr key={r.id}><td>{fmt(r.created_at)}</td><td>{eventNames[r.event]||r.event}</td><td className="mono">{r.subject.slice(0,12)}</td><td className="mono">{r.actor?.slice(0,12)||"–"}</td></tr>)}</tbody></table>{filtered?.length===0&&<p>Keine Ereignisse.</p>}</div></section>;
}
function Links({state}:{state:AuthState}){
 const q=useQuery({queryKey:["work-links"],queryFn:()=>api<WorkLink[]>("/api/work/links")});const client=useQueryClient();const [selected,setSelected]=useState<WorkLink|null>(null),[url,setUrl]=useState(""),[error,setError]=useState(""),[busy,setBusy]=useState(false);
 async function inspect(l:WorkLink){setSelected(l);setUrl("");setBusy(true);setError("");try{const d=await api<{defanged_url:string}>("/api/work/links/"+l.id+"/inspect","POST",undefined,state.csrf);setUrl(d.defanged_url);}catch(e){setError(errorText(e));}finally{setBusy(false);}}
 async function decide(d:"approve"|"deny"){if(!selected)return;setBusy(true);try{await api("/api/work/links/"+selected.id+"/decision","POST",{decision:d},state.csrf);setSelected(null);setUrl("");await client.invalidateQueries({queryKey:["work-links"]});}catch(e){setError(errorText(e));}finally{setBusy(false);}}
 return <><div className="page-toolbar"><p>Fachliche Prüfung von geschützten Links. Die Zielseite wird nicht automatisch aufgerufen.</p><button className="secondary" onClick={()=>q.refetch()}>Aktualisieren</button></div><section className="sys-card"><ErrorBox error={q.error}/><div className="table-scroll"><table><thead><tr><th>Ziel-Domain</th><th>Status</th><th>Ablauf</th><th>Prüfung</th></tr></thead><tbody>{q.data?.map(l=><tr key={l.id}><td>{l.domain}</td><td>{statusNames[l.status]||l.status}</td><td>{fmt(l.expires_at)}</td><td><button className="small" disabled={busy} onClick={()=>inspect(l)}>Prüfen</button></td></tr>)}</tbody></table>{q.data?.length===0&&<p>Keine aktiven Links.</p>}</div></section>
 {selected&&<section className="sys-card"><h2>Link prüfen</h2><p>{selected.domain}</p>{url&&<p className="defanged-target">{url}</p>}<p>Die Freigabe ist keine Garantie für sichere Inhalte.</p>{error&&<p role="alert" className="alert">{error}</p>}<div className="button-row"><button disabled={busy||!url} onClick={()=>decide("approve")}>Freigeben</button><button className="danger-btn" disabled={busy} onClick={()=>decide("deny")}>Sperren</button><button className="secondary" onClick={()=>{setSelected(null);setUrl("");}}>Abbrechen</button></div></section>}</>;
}
function Info({onPage}:{onPage:(p:Page)=>void}){
 const q=useQuery({queryKey:["info"],queryFn:()=>api<{name:string;version:string;status:string;license:string}>("/api/info")});
 return <section className="sys-card info"><BrandLogo product className="info-logo"/><h2>VAMIREO.linkprotect</h2><ErrorBox error={q.error}/>{q.data&&<dl><dt>Version</dt><dd>{q.data.version}</dd><dt>Status</dt><dd>{q.data.status}</dd><dt>Lizenz</dt><dd>{q.data.license}</dd></dl>}<div className="button-row"><button className="secondary" onClick={()=>onPage("changelog")}>Changelog</button><button className="secondary" onClick={()=>onPage("handbook")}>Handbuch</button></div></section>;
}
function Doc({text}:{text:string}){
 const [search,setSearch]=useState("");
 const lines=text.split("\n");const hits=search.trim()?lines.filter(x=>x.toLowerCase().includes(search.toLowerCase())).length:0;
 return <section className="sys-card documentation"><div className="page-toolbar"><label>Im Dokument suchen<input value={search} onChange={e=>setSearch(e.target.value)} /></label><button className="secondary" onClick={()=>window.print()}>Drucken / als PDF speichern</button></div>{search&&<p role="status">{hits} Zeilen mit Treffern</p>}<div className="doc-text">{lines.map((l,i)=>{const match=search&&l.toLowerCase().includes(search.toLowerCase());return l.startsWith("### ")?<h3 key={i}>{l.slice(4)}</h3>:l.startsWith("## ")?<h2 key={i}>{l.slice(3)}</h2>:l.startsWith("# ")?<h2 key={i}>{l.slice(2)}</h2>:l?<p key={i}>{match?<mark>{l}</mark>:l}</p>:null;})}</div></section>;
}
function SettingsPanel({state,theme,setTheme,onState}:{state:AuthState;theme:"auto"|"light"|"dark";setTheme:(t:"auto"|"light"|"dark")=>void;onState:(s:AuthState)=>void}){
 const [current,setCurrent]=useState(""),[password,setPassword]=useState(""),[repeat,setRepeat]=useState(""),[error,setError]=useState(""),[busy,setBusy]=useState(false);
 async function submit(e:FormEvent){e.preventDefault();if(password!==repeat){setError("Passwörter stimmen nicht überein.");return;}setBusy(true);setError("");try{onState(await api<AuthState>("/api/auth/password","POST",{current,password},state.csrf));}catch(e){setError(errorText(e));}finally{setBusy(false);}}
 return <div className="org-grid"><section className="sys-card"><h2>Darstellung</h2><label>Farbschema<select value={theme} onChange={e=>setTheme(e.target.value as typeof theme)}><option value="auto">Wie das Gerät</option><option value="light">Hell</option><option value="dark">Dunkel</option></select></label><h2>Zwei-Faktor-Anmeldung</h2><p>{state.user.source==="local"?"Aktiv. Die Zwei-Faktor-Anmeldung kann in diesem Entwicklungsstand nicht deaktiviert werden.":"Die Anmeldung erfolgt über Active Directory."}</p></section>{state.user.source==="local"?<section className="sys-card"><h2>Passwort ändern</h2><form className="form" onSubmit={submit}><label>Aktuelles Passwort<input type="password" required value={current} onChange={e=>setCurrent(e.target.value)}/></label><label>Neues Passwort<input type="password" minLength={12} required value={password} onChange={e=>setPassword(e.target.value)}/></label><label>Wiederholung<input type="password" minLength={12} required value={repeat} onChange={e=>setRepeat(e.target.value)}/></label><button disabled={busy}>Passwort ändern</button></form>{error&&<p role="alert" className="alert">{error}</p>}</section>:<section className="sys-card"><h2>AD-Konto</h2><p>Das Passwort wird ausschließlich im Active Directory verwaltet.</p></section>}</div>;
}
