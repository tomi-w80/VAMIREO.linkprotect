import { useCallback, useEffect, useMemo, useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { AuthFrame, AuthPanel, Recovery } from "./AuthPanel";
import { api, ApiError, errorText, SESSION_EXPIRED, setCsrf, type AuthState } from "./client";
import { SessionContext, type Session } from "./session";
import { Shell } from "./shell/Shell";

export function Root() {
  const [state, setState] = useState<AuthState | null>(null);
  const [ready, setReady] = useState(false);
  const [fatal, setFatal] = useState("");
  const [recovery, setRecovery] = useState<string[] | null>(null);
  const client = useQueryClient();

  const update = useCallback((next: AuthState | null) => {
    const { recovery_codes, ...rest } = next ?? {};
    setCsrf(next?.csrf ?? "");
    if (recovery_codes) setRecovery(recovery_codes);
    setState(next ? (rest as AuthState) : null);
  }, []);
  const clear = useCallback(() => {
    client.clear();
    setRecovery(null);
    update(null);
  }, [client, update]);
  const load = useCallback(() => {
    api
      .get<AuthState>("/api/auth/session")
      .then(update)
      .catch((e: unknown) => {
        if (!(e instanceof ApiError) || e.status !== 401) setFatal(errorText(e));
      })
      .finally(() => setReady(true));
  }, [update]);

  useEffect(() => {
    load();
    window.addEventListener(SESSION_EXPIRED, clear);
    return () => window.removeEventListener(SESSION_EXPIRED, clear);
  }, [load, clear]);

  // Regelmäßige Prüfung: Widerruf, Rollenänderung und AD-Status wirken auch ohne Mausklick. Sie hält die
  // Sitzung nicht wach.
  const active = state?.stage === "active";
  useEffect(() => {
    if (!active) return;
    const timer = window.setInterval(() => {
      api
        .get<AuthState>("/api/auth/session?check=true")
        .then(update)
        .catch((e: unknown) => e instanceof ApiError && e.status === 401 && clear());
    }, 60_000);
    return () => window.clearInterval(timer);
  }, [active, update, clear]);

  const logout = useCallback(async () => {
    try {
      await api.post("/api/auth/logout");
    } catch (e) {
      if (!(e instanceof ApiError) || e.status !== 401) throw e;
    }
    sessionStorage.setItem("lp-skip-windows", "1");
    clear();
  }, [clear]);

  const session = useMemo<Session | null>(
    () => state && { ...state, can: (p) => !p || state.permissions.includes(p), update, logout },
    [state, update, logout],
  );

  if (!ready)
    return (
      <AuthFrame>
        <p role="status">Sitzung wird geprüft…</p>
      </AuthFrame>
    );
  if (fatal)
    return (
      <AuthFrame>
        <h1>Verbindung nicht verfügbar</h1>
        <p role="alert">{fatal}</p>
        <button
          onClick={() => {
            setFatal("");
            setReady(false);
            load();
          }}
        >
          Erneut versuchen
        </button>
      </AuthFrame>
    );
  if (recovery) return <Recovery codes={recovery} onDone={() => setRecovery(null)} />;
  if (!session || session.stage !== "active")
    return <AuthPanel key={state?.stage ?? "login"} state={state} onState={update} onLogout={logout} />;
  return (
    <SessionContext.Provider value={session}>
      <Shell />
    </SessionContext.Provider>
  );
}
