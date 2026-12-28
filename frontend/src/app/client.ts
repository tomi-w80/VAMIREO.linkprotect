export type User = {
  id: string;
  username: string;
  display_name: string;
  email: string;
  role: string;
  source: "local" | "ad";
  active: boolean;
  mfa: boolean;
  password_change_required: boolean;
  avatar_version: string | null;
  last_login_at: string | null;
};
export type AuthState = {
  stage: "password_change" | "mfa_setup" | "mfa_verify" | "active";
  user: User;
  csrf: string;
  auth_method?: "local" | "ldap" | "kerberos";
  role_name: string;
  permissions: string[];
  recovery_codes?: string[];
};
export type Page<T> = { total: number; page: number; page_size: number; items: T[] };

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message);
  }
}

/** Wird ausgelöst, wenn die Sitzung auf dem Server nicht mehr gilt. */
export const SESSION_EXPIRED = "lp-session-expired";

let csrf = "";
export function setCsrf(token: string): void {
  csrf = token;
}

/** `background`: regelmäßige Abfragen verlängern die Sitzung nicht. */
type Options = { signal?: AbortSignal; background?: boolean };

async function request<T>(method: string, path: string, body?: unknown, options: Options = {}): Promise<T> {
  const headers: Record<string, string> = {};
  if (method !== "GET" && csrf) headers["X-CSRF-Token"] = csrf;
  if (options.background) headers["X-VAMIREO-Background"] = "1";
  if (path === "/api/auth/login" || path === "/api/auth/windows") headers["X-VAMIREO-Login"] = "1";
  let payload: BodyInit | undefined;
  if (body instanceof Blob) {
    headers["Content-Type"] = "application/octet-stream";
    payload = body;
  } else if (body !== undefined) {
    headers["Content-Type"] = "application/json";
    payload = JSON.stringify(body);
  }
  const res = await fetch(path, {
    method,
    headers,
    body: payload,
    credentials: "same-origin",
    cache: "no-store",
    referrerPolicy: "no-referrer",
    signal: options.signal,
  });
  if (!res.ok) {
    let message = res.status === 422 ? "Bitte prüfen Sie die Eingaben." : "Dienst derzeit nicht verfügbar.";
    try {
      const data = (await res.json()) as { detail?: unknown };
      if (typeof data.detail === "string") message = data.detail;
    } catch {
      // Antwort ohne JSON (z. B. vom Proxy): allgemeine Meldung
    }
    if (res.status === 401 && !path.startsWith("/api/auth/"))
      window.dispatchEvent(new Event(SESSION_EXPIRED));
    throw new ApiError(res.status, message);
  }
  return res.json() as Promise<T>;
}

export const api = {
  get: <T>(path: string, options?: Options) => request<T>("GET", path, undefined, options),
  post: <T>(path: string, body?: unknown, options?: Options) => request<T>("POST", path, body, options),
  put: <T>(path: string, body?: unknown) => request<T>("PUT", path, body),
  delete: <T>(path: string) => request<T>("DELETE", path),
};

export const errorText = (e: unknown): string =>
  e instanceof Error ? e.message : "Ein Fehler ist aufgetreten.";

/** Abfrageparameter ohne leere Werte. */
export function query(values: Record<string, string | number | undefined>): string {
  const params = new URLSearchParams();
  for (const [k, v] of Object.entries(values)) if (v !== undefined && v !== "") params.set(k, String(v));
  const text = params.toString();
  return text ? "?" + text : "";
}
