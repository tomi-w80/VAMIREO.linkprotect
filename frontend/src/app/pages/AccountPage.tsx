import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { MfaSecret } from "../AuthPanel";
import { api, type AuthState, type User } from "../client";
import { useSession } from "../session";
import { useTheme, type Theme } from "../shell/theme";
import { Avatar, Check, ErrorBox, Field, Outcome, PageHead, RecoveryCodes, Success, useAction } from "../ui";

type Kind = { kind: string; label: string; mail: boolean; shared: boolean };
type Profile = User & { mail_kinds: Kind[]; recovery_codes_left: number };

export default function AccountPage() {
  const { user } = useSession();
  const { data, error } = useQuery({
    queryKey: ["profile"],
    queryFn: () => api.get<Profile>("/api/me/profile"),
  });
  return (
    <>
      <PageHead title="Benutzereinstellungen" intro="Diese Angaben gelten nur für Ihr eigenes Konto." />
      <ErrorBox error={error} />
      <div className="grid-2">
        <Picture />
        <Appearance />
        {data && <MailPreferences profile={data} />}
        {user.source === "local" ? (
          <>
            <Password />
            {data && <SecondFactor left={data.recovery_codes_left} />}
          </>
        ) : (
          <section className="card">
            <h2>AD-Konto</h2>
            <p>
              Name, E-Mail-Adresse und Passwort werden ausschließlich im Active Directory verwaltet. Dort gilt
              auch der Schutz Ihrer Anmeldung.
            </p>
          </section>
        )}
      </div>
    </>
  );
}

const MAX_IMAGE = 1024 * 1024;

function Picture() {
  const session = useSession();
  const [tooLarge, setTooLarge] = useState(false);
  const save = useAction(
    (file: File | null) =>
      file
        ? api.put<{ avatar_version: string | null }>("/api/me/avatar", file)
        : api.delete<{ avatar_version: string | null }>("/api/me/avatar"),
    ["users"],
    ({ avatar_version }) => session.update({ ...session, user: { ...session.user, avatar_version } }),
  );
  return (
    <section className="card">
      <h2>Profilbild</h2>
      <div className="picture">
        <Avatar user={session.user} size={96} />
        <p className="muted">
          Das Bild ist für alle angemeldeten Personen sichtbar. Ohne Bild erscheinen Ihre Initialen.
        </p>
      </div>
      <Field
        label="Bild auswählen"
        hint="PNG, JPEG oder WebP, höchstens 1 MB. Die Datei wird auf Schadsoftware geprüft."
      >
        {(ids) => (
          <input
            {...ids}
            type="file"
            accept="image/png,image/jpeg,image/webp"
            disabled={save.isPending}
            onChange={(e) => {
              const file = e.target.files?.[0];
              setTooLarge(!!file && file.size > MAX_IMAGE);
              if (file && file.size <= MAX_IMAGE) save.mutate(file);
              e.target.value = "";
            }}
          />
        )}
      </Field>
      {tooLarge && <ErrorBox error={new Error("Das Bild ist größer als 1 MB.")} />}
      <Outcome action={save}>Profilbild aktualisiert.</Outcome>
      {session.user.avatar_version && (
        <button className="secondary" disabled={save.isPending} onClick={() => save.mutate(null)}>
          Bild entfernen
        </button>
      )}
    </section>
  );
}

function Appearance() {
  const [theme, setTheme] = useTheme();
  return (
    <section className="card">
      <h2>Darstellung</h2>
      <Field label="Farbschema" hint="Die Auswahl gilt für diesen Browser.">
        {(ids) => (
          <select {...ids} value={theme} onChange={(e) => setTheme(e.target.value as Theme)}>
            <option value="auto">Wie das Gerät</option>
            <option value="light">Hell</option>
            <option value="dark">Dunkel</option>
          </select>
        )}
      </Field>
    </section>
  );
}

function MailPreferences({ profile }: { profile: Profile }) {
  const client = useQueryClient();
  const save = useAction(
    (kinds: Kind[]) =>
      api.put<Kind[]>("/api/me/mail-prefs", {
        mail_prefs: Object.fromEntries(kinds.map((k) => [k.kind, k.mail])),
      }),
    [],
    (mail_kinds) => client.setQueryData(["profile"], { ...profile, mail_kinds }),
  );
  return (
    <section className="card">
      <h2>Benachrichtigungen per E-Mail</h2>
      <p className="muted">
        {profile.email
          ? `An ${profile.email}. In der Anwendung erscheinen die Benachrichtigungen immer.`
          : "Für Ihr Konto ist keine E-Mail-Adresse hinterlegt. Benachrichtigungen erscheinen nur in der Anwendung."}
      </p>
      {profile.mail_kinds.map((k) => (
        <Check
          key={k.kind}
          label={k.label}
          hint={k.shared ? "Geht derzeit nur an die gemeinsame Adresse Ihrer Organisation." : undefined}
          checked={k.mail && !k.shared}
          disabled={save.isPending || !profile.email || k.shared}
          onChange={(e) =>
            save.mutate(
              profile.mail_kinds.map((x) => (x.kind === k.kind ? { ...x, mail: e.target.checked } : x)),
            )
          }
        />
      ))}
      <Outcome action={save}>Gespeichert.</Outcome>
    </section>
  );
}

function Password() {
  const { update } = useSession();
  const [form, setForm] = useState({ current: "", password: "", repeat: "" });
  const save = useAction(
    async () => {
      if (form.password !== form.repeat) throw new Error("Die neuen Passwörter stimmen nicht überein.");
      return api.post<AuthState>("/api/auth/password", { current: form.current, password: form.password });
    },
    [],
    update,
  );
  const field = (key: keyof typeof form, label: string, complete: string, hint?: string) => (
    <Field label={label} hint={hint}>
      {(ids) => (
        <input
          {...ids}
          type="password"
          required
          autoComplete={complete}
          minLength={key === "current" ? undefined : 12}
          maxLength={256}
          value={form[key]}
          onChange={(e) => setForm({ ...form, [key]: e.target.value })}
        />
      )}
    </Field>
  );
  return (
    <section className="card">
      <h2>Passwort ändern</h2>
      <form
        className="form"
        onSubmit={(e) => {
          e.preventDefault();
          save.mutate();
        }}
      >
        {field("current", "Aktuelles Passwort", "current-password")}
        {field("password", "Neues Passwort", "new-password", "Mindestens 12 Zeichen.")}
        {field("repeat", "Neues Passwort wiederholen", "new-password")}
        <p className="muted">
          Danach werden alle Ihre Sitzungen beendet und der zweite Faktor erneut abgefragt.
        </p>
        <ErrorBox error={save.error} />
        <button disabled={save.isPending}>Passwort ändern</button>
      </form>
    </section>
  );
}

/** Der bisherige Faktor bleibt gültig, bis der neue bestätigt ist. */
function SecondFactor({ left }: { left: number }) {
  const [code, setCode] = useState("");
  const [secret, setSecret] = useState("");
  const [codes, setCodes] = useState<string[] | null>(null);
  const show = (r: { recovery_codes: string[] }) => {
    setCodes(r.recovery_codes);
    setSecret("");
    setCode("");
  };
  const start = useAction(
    () => api.post<{ manual_key: string }>("/api/me/mfa/start", { code }),
    ["profile"],
    (r) => {
      setSecret(r.manual_key);
      setCode("");
    },
  );
  const confirm = useAction(
    () => api.post<{ recovery_codes: string[] }>("/api/me/mfa/confirm", { code }),
    ["profile"],
    show,
  );
  const renew = useAction(
    () => api.post<{ recovery_codes: string[] }>("/api/me/mfa/recovery-codes", { code }),
    ["profile"],
    show,
  );
  const busy = start.isPending || confirm.isPending || renew.isPending;
  return (
    <section className="card">
      <h2>Zwei-Faktor-Anmeldung</h2>
      <p>
        Für lokale Konten verpflichtend und eingerichtet. Verbleibende Wiederherstellungscodes: <b>{left}</b>
      </p>
      {codes ? (
        <>
          <Success>Neue Wiederherstellungscodes erstellt. Die bisherigen gelten nicht mehr.</Success>
          <RecoveryCodes codes={codes} />
          <p>Die Codes werden nur jetzt angezeigt.</p>
          <button onClick={() => setCodes(null)}>Ich habe die Codes sicher verwahrt</button>
        </>
      ) : (
        <form
          className="form"
          onSubmit={(e) => {
            e.preventDefault();
            if (secret) confirm.mutate();
            else start.mutate();
          }}
        >
          {secret && <MfaSecret qr="/api/me/mfa/qr" secret={secret} />}
          <Field
            label={
              secret
                ? "Code aus der neuen App-Einrichtung"
                : "Aktueller Einmalcode oder Wiederherstellungscode"
            }
          >
            {(ids) => (
              <input
                {...ids}
                required
                autoComplete="one-time-code"
                maxLength={64}
                value={code}
                onChange={(e) => setCode(e.target.value)}
              />
            )}
          </Field>
          <ErrorBox error={secret ? confirm.error : (start.error ?? renew.error)} />
          <div className="button-row">
            <button disabled={busy}>{secret ? "Neue Einrichtung bestätigen" : "Neu einrichten"}</button>
            {secret ? (
              <button type="button" className="secondary" onClick={() => setSecret("")}>
                Abbrechen
              </button>
            ) : (
              <button
                type="button"
                className="secondary"
                disabled={busy || !code}
                onClick={() => renew.mutate()}
              >
                Nur Codes erneuern
              </button>
            )}
          </div>
        </form>
      )}
    </section>
  );
}
