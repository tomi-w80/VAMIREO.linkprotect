export type Role = "none"|"sys_admin"|"reviewer";
export type User = {id:string;username:string;display_name:string;role:Role;source:string;active:boolean;mfa:boolean;password_change_required:boolean};
export type AuthState = {stage:"password_change"|"mfa_setup"|"mfa_verify"|"active";user:User;csrf:string;auth_method?:"local"|"ldap"|"kerberos";permissions:string[];recovery_codes?:string[]};
export type Org = {name:string;short_name:string;address:string;phone:string;email:string;website:string;has_logo:boolean};
export type RuleRole = {id:Role;label:string;permissions:string[]};
export type AuditRow = {id:number;event:string;subject:string;actor:string|null;created_at:string};
export type WorkLink = {id:string;domain:string;status:string;created_at:string;expires_at:string};
export const roleNames:Record<Role,string>={none:"Keine Rechte",sys_admin:"Systemadministration",reviewer:"Linkprüfung"};
export class ApiError extends Error {constructor(public status:number,message:string){super(message);}}
export async function api<T>(path:string,method="GET",body?:unknown,csrf?:string,signal?:AbortSignal):Promise<T>{
  const headers:Record<string,string>={};
  if(csrf) headers["X-CSRF-Token"]=csrf;
  if(path==="/api/auth/login"||path==="/api/auth/windows") headers["X-VAMIREO-Login"]="1";
  let payload:BodyInit|undefined;
  if(body instanceof File){headers["Content-Type"]="application/octet-stream";payload=body;}
  else if(body!==undefined){headers["Content-Type"]="application/json";payload=JSON.stringify(body);}
  const res=await fetch(path,{method,headers,body:payload,credentials:"same-origin",cache:"no-store",referrerPolicy:"no-referrer",signal});
  if(!res.ok){
    let msg="Dienst derzeit nicht verfügbar.";
    try {const d=await res.json(); if(typeof d.detail==="string")msg=d.detail;} catch {}
    if(res.status===401 && !path.startsWith("/api/auth/")) window.dispatchEvent(new Event("lp-session-expired"));
    throw new ApiError(res.status,msg);
  }
  return res.json() as Promise<T>;
}
export function fmt(date:string){return new Intl.DateTimeFormat("de-DE",{dateStyle:"short",timeStyle:"short",timeZone:"Europe/Berlin"}).format(new Date(date));}
