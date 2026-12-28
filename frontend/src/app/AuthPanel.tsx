import { useCallback, useEffect, useRef, useState, type FormEvent, type ReactNode } from "react";
import { useQuery } from "@tanstack/react-query";
import { BrandLogo, useBranding } from "../shared/branding";
import { api, errorText, type AuthState } from "./client";
import { Icon } from "./shell/Icon";
import { Check, Field, RecoveryCodes } from "./ui";

export function AuthFrame({ children }: { children: ReactNode }) {
  const { data } = useBranding();
  return (
    <div className="auth-page">
      <header>
        <BrandLogo className="brand-logo" />
        <span className="topbar-name">
          <b>VAMIREO.linkprotect</b>
          {data?.name && <small>{data.name}</small>}
        </span>
      </header>
      <main>
        <section className="card auth-card">{children}</section>
      </main>
      <footer>
        {data?.has_logo && <BrandLogo product className="info-logo" />}
        VAMIREO.linkprotect {__APP_VERSION__} · Entwicklungsstand · nicht produktionsbereit
      </footer>
    </div>
  );
}

export function Recovery({ codes, onDone }: { codes: string[]; onDone: () => void }) {
  const [saved, setSaved] = useState(false);
  return (
    <AuthFrame>
      <h1>Wiederherstellungscodes</h1>
      <p>
        Diese zehn Codes werden nur jetzt angezeigt. Bewahren Sie sie sicher getrennt vom Passwort auf. Jeder
        Code funktioniert einmal.
      </p>
      <RecoveryCodes codes={codes} />
      <Check
        label="Ich habe die Codes sicher verwahrt."
        checked={saved}
        onChange={(e) => setSaved(e.target.checked)}
      />
      <button disabled={!saved} onClick={onDone}>
        Weiter zur Anwendung
      </button>
    </AuthFrame>
  );
}

const TEXTS = {
  login: ["Anmelden", "Melden Sie sich mit Ihrem AD- oder lokalen Konto an."],
  password_change: ["Passwort ändern", "Legen Sie ein eigenes Passwort fest, bevor Sie fortfahren."],
  mfa_setup: [
    "Zwei-Faktor einrichten",
    "Richten Sie eine Authenticator-App ein. Die Anmeldung ist erst danach vollständig.",
  ],
  mfa_verify: [
    "Zwei-Faktor bestätigen",
    "Geben Sie einen aktuellen Code aus Ihrer Authenticator-App oder einen Wiederherstellungscode ein.",
  ],
} as const;

/** Anmeldung bis zur vollständigen Sitzung. Je Schritt neu eingehängt, damit keine Eingabe übrig bleibt. */
export function AuthPanel({
  state,
  onState,
  onLogout,
}: {
  state: AuthState | null;
  onState: (s: AuthState) => void;
  onLogout: () => Promise<void>;
}) {
  const stage = state && state.stage !== "active" ? state.stage : "login";
  const [form, setForm] = useState({ username: "", password: "", next: "", repeat: "", code: "" });
  const [secret, setSecret] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const windows = useQuery({
    queryKey: ["windows-status"],
    queryFn: () => api.get<{ enabled: boolean; auto_login: boolean }>("/api/auth/windows/status"),
    enabled: stage === "login",
  });
  const tried = useRef(false);

  const run = useCallback(async (task: () => Promise<unknown>) => {
    tried.current = true;
    setError("");
    setBusy(true);
    try {
      await task();
    } catch (e) {
      setError(errorText(e));
    } finally {
      setBusy(false);
    }
  }, []);
  const windowsLogin = useCallback(
    () =>
      run(async () => {
        const signal = AbortSignal.timeout(8000);
        try {
          onState(await api.post<AuthState>("/api/auth/windows", undefined, { signal }));
        } catch {
          throw new Error(
            signal.aborted
              ? "Windows-Anmeldung nicht verfügbar. Bitte normal anmelden."
              : "Windows-Anmeldung fehlgeschlagen. Bitte normal anmelden.",
          );
        }
      }),
    [run, onState],
  );
  useEffect(() => {
    if (
      windows.data?.enabled &&
      windows.data.auto_login &&
      !tried.current &&
      !sessionStorage.getItem("lp-skip-windows")
    )
      void windowsLogin();
  }, [windows.data, windowsLogin]);

  const submit = (e: FormEvent) => {
    e.preventDefault();
    void run(async () => {
      if (stage === "password_change") {
        if (form.next !== form.repeat) throw new Error("Die neuen Passwörter stimmen nicht überein.");
        onState(
          await api.post<AuthState>("/api/auth/password", { current: form.password, password: form.next }),
        );
      } else if (stage === "login")
        onState(
          await api.post<AuthState>("/api/auth/login", { username: form.username, password: form.password }),
        );
      else
        onState(
          await api.post<AuthState>(
            stage === "mfa_setup" ? "/api/auth/mfa/confirm" : "/api/auth/mfa/verify",
            {
              code: form.code,
            },
          ),
        );
    });
  };
  const input = (key: keyof typeof form) => ({
    required: true,
    value: form[key],
    onChange: (e: { target: { value: string } }) => setForm({ ...form, [key]: e.target.value }),
  });

  return (
    <AuthFrame>
      <div className="auth-icon">
        <Icon name="shield" size={30} />
      </div>
      <h1>{TEXTS[stage][0]}</h1>
      <p>{TEXTS[stage][1]}</p>
      {stage === "mfa_setup" && !secret ? (
        <button
          disabled={busy}
          onClick={() =>
            void run(async () =>
              setSecret((await api.post<{ manual_key: string }>("/api/auth/mfa/setup")).manual_key),
            )
          }
        >
          Einrichtung starten
        </button>
      ) : (
        <form className="form" onSubmit={submit}>
          {stage === "login" && (
            <Field label="Benutzername">
              {(ids) => <input {...ids} autoComplete="username" maxLength={64} {...input("username")} />}
            </Field>
          )}
          {(stage === "login" || stage === "password_change") && (
            <Field label={stage === "login" ? "Passwort" : "Aktuelles Passwort"}>
              {(ids) => (
                <input
                  {...ids}
                  type="password"
                  autoComplete="current-password"
                  maxLength={256}
                  {...input("password")}
                />
              )}
            </Field>
          )}
          {stage === "password_change" && (
            <>
              <Field label="Neues Passwort" hint="Mindestens 12 Zeichen.">
                {(ids) => (
                  <input
                    {...ids}
                    type="password"
                    autoComplete="new-password"
                    minLength={12}
                    {...input("next")}
                  />
                )}
              </Field>
              <Field label="Neues Passwort wiederholen">
                {(ids) => (
                  <input
                    {...ids}
                    type="password"
                    autoComplete="new-password"
                    minLength={12}
                    {...input("repeat")}
                  />
                )}
              </Field>
            </>
          )}
          {stage === "mfa_setup" && <MfaSecret qr="/api/auth/mfa/qr" secret={secret} />}
          {(stage === "mfa_setup" || stage === "mfa_verify") && (
            <Field label={stage === "mfa_verify" ? "Einmalcode oder Wiederherstellungscode" : "Einmalcode"}>
              {(ids) => (
                <input
                  {...ids}
                  autoComplete="one-time-code"
                  inputMode={stage === "mfa_setup" ? "numeric" : "text"}
                  maxLength={64}
                  {...input("code")}
                />
              )}
            </Field>
          )}
          <button type="submit" disabled={busy}>
            {busy ? "Bitte warten…" : stage === "login" ? "Anmelden" : "Bestätigen"}
          </button>
        </form>
      )}
      {stage === "login" && windows.data?.enabled && (
        <button className="secondary" disabled={busy} onClick={() => void windowsLogin()}>
          Mit Windows-Anmeldung anmelden
        </button>
      )}
      {error && (
        <p role="alert" className="alert">
          {error}
        </p>
      )}
      {state && (
        <button className="secondary" disabled={busy} onClick={() => void run(onLogout)}>
          Anmeldung abbrechen
        </button>
      )}
    </AuthFrame>
  );
}

export function MfaSecret({ qr, secret }: { qr: string; secret: string }) {
  return (
    <div className="mfa-setup">
      <img src={qr} alt="QR-Code zur Einrichtung der Authenticator-App" width="180" height="180" />
      <p>Alternativ Einrichtungsschlüssel:</p>
      <code>{secret}</code>
    </div>
  );
}
