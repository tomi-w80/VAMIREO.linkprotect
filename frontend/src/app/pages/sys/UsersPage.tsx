import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { api, type User } from "../../client";
import { fmtTime } from "../../format";
import { useSession } from "../../session";
import { Avatar, Check, Dialog, ErrorBox, Field, PageHead, Success, Table, useAction } from "../../ui";

type Account = User & { role_name: string };
type RoleOption = { id: string; name: string; area: "sys" | "work"; grantable: boolean };
type Open = { kind: "create" } | { kind: "import" } | { kind: "edit"; user: Account };

export default function UsersPage() {
  const { can, user: me } = useSession();
  const [search, setSearch] = useState("");
  const [open, setOpen] = useState<Open | null>(null);
  const [done, setDone] = useState("");
  const { data, error } = useQuery({
    queryKey: ["users"],
    queryFn: () => api.get<Account[]>("/api/sys/users"),
  });
  const wanted = search.trim().toLowerCase();
  const shown = data?.filter((u) =>
    `${u.username} ${u.display_name} ${u.role_name}`.toLowerCase().includes(wanted),
  );
  const finish = (text: string) => {
    setOpen(null);
    setDone(text);
  };
  const show = (next: Open) => {
    setDone("");
    setOpen(next);
  };
  const write = can("sys.users.write");
  return (
    <>
      <PageHead title="Benutzer" intro="Lokale und AD-Konten. Neue Konten haben zunächst keine Rechte.">
        {write && (
          <>
            <button onClick={() => show({ kind: "create" })}>Benutzer anlegen</button>
            <button className="secondary" onClick={() => show({ kind: "import" })}>
              Aus dem AD übernehmen
            </button>
          </>
        )}
      </PageHead>
      <div className="filters">
        <Field label="Suchen">
          {(ids) => (
            <input {...ids} type="search" value={search} onChange={(e) => setSearch(e.target.value)} />
          )}
        </Field>
      </div>
      <ErrorBox error={error} />
      {done && <Success>{done}</Success>}
      {shown && (
        <section className="card">
          {shown.length ? (
            <Table
              label="Benutzerkonten"
              head={[
                "Benutzer",
                "Anmeldeart",
                "Rolle",
                "Zustand",
                "Letzte Anmeldung",
                ...(write ? ["Aktion"] : []),
              ]}
            >
              {shown.map((u) => (
                <tr key={u.id}>
                  <td>
                    <div className="person">
                      <Avatar user={u} />
                      <div>
                        <strong>{u.display_name}</strong>
                        <small>{u.username}</small>
                      </div>
                    </div>
                  </td>
                  <td>
                    {u.source === "ad" ? "AD" : "Lokal"}
                    {u.source === "local" && (
                      <small>{u.mfa ? "Zwei-Faktor eingerichtet" : "Zwei-Faktor fehlt"}</small>
                    )}
                  </td>
                  <td>{u.role_name}</td>
                  <td>{u.active ? "Aktiv" : "Gesperrt"}</td>
                  <td>{fmtTime(u.last_login_at)}</td>
                  {write && (
                    <td>
                      {u.id === me.id ? (
                        "Eigenes Konto"
                      ) : (
                        <button className="secondary" onClick={() => show({ kind: "edit", user: u })}>
                          Bearbeiten<span className="sr-only">{u.username}</span>
                        </button>
                      )}
                    </td>
                  )}
                </tr>
              ))}
            </Table>
          ) : (
            <p>Keine Konten gefunden.</p>
          )}
        </section>
      )}
      {open?.kind === "create" && <Create onClose={() => setOpen(null)} onDone={finish} />}
      {open?.kind === "import" && <Import users={data ?? []} onClose={() => setOpen(null)} onDone={finish} />}
      {open?.kind === "edit" && <Edit user={open.user} onClose={() => setOpen(null)} onDone={finish} />}
    </>
  );
}

type FormProps = { onClose: () => void; onDone: (text: string) => void };

function Create({ onClose, onDone }: FormProps) {
  const [form, setForm] = useState({ username: "", display_name: "", email: "", password: "" });
  const save = useAction(
    () => api.post<User>("/api/sys/users", form),
    ["users"],
    (u) => onDone(`Konto ${u.username} angelegt. Bitte jetzt eine Rolle zuweisen.`),
  );
  const input = (key: keyof typeof form) => ({
    value: form[key],
    onChange: (e: { target: { value: string } }) => setForm({ ...form, [key]: e.target.value }),
  });
  return (
    <Dialog title="Benutzer anlegen" onClose={onClose}>
      <form
        className="form"
        onSubmit={(e) => {
          e.preventDefault();
          save.mutate();
        }}
      >
        <Field label="Benutzername">
          {(ids) => (
            <input {...ids} required minLength={3} maxLength={64} autoComplete="off" {...input("username")} />
          )}
        </Field>
        <Field label="Anzeigename">
          {(ids) => <input {...ids} required maxLength={128} autoComplete="off" {...input("display_name")} />}
        </Field>
        <Field label="E-Mail-Adresse (optional)" hint="Für Benachrichtigungen.">
          {(ids) => <input {...ids} type="email" maxLength={254} autoComplete="off" {...input("email")} />}
        </Field>
        <Field
          label="Startpasswort"
          hint="Mindestens 12 Zeichen. Es muss bei der ersten Anmeldung geändert werden."
        >
          {(ids) => (
            <input
              {...ids}
              type="password"
              required
              minLength={12}
              maxLength={256}
              autoComplete="new-password"
              {...input("password")}
            />
          )}
        </Field>
        <ErrorBox error={save.error} />
        <button disabled={save.isPending}>Konto anlegen</button>
      </form>
    </Dialog>
  );
}

function Import({ users, onClose, onDone }: FormProps & { users: Account[] }) {
  const [username, setUsername] = useState("");
  const [copy, setCopy] = useState("");
  const roles = useRoles();
  const work = new Set(roles.data?.filter((r) => r.area === "work" && r.id !== "none").map((r) => r.id));
  const save = useAction(
    () => api.post<User>("/api/sys/ldap/import", { username, copy_from: copy || null }),
    ["users"],
    (u) => onDone(`${u.display_name} wurde aus dem AD übernommen.`),
  );
  return (
    <Dialog title="Konto aus dem AD übernehmen" onClose={onClose}>
      <form
        className="form"
        onSubmit={(e) => {
          e.preventDefault();
          save.mutate();
        }}
      >
        <p>
          Das Konto muss Mitglied der Zugangsgruppe sein. Es kann danach mit dem AD-Passwort genutzt werden.
        </p>
        <Field label="AD-Benutzername">
          {(ids) => (
            <input
              {...ids}
              required
              maxLength={64}
              value={username}
              onChange={(e) => setUsername(e.target.value)}
            />
          )}
        </Field>
        <Field label="Fachliche Rolle übernehmen von (optional)">
          {(ids) => (
            <select {...ids} value={copy} onChange={(e) => setCopy(e.target.value)}>
              <option value="">Keine Rechte</option>
              {users
                .filter((u) => u.active && work.has(u.role))
                .map((u) => (
                  <option key={u.id} value={u.id}>
                    {u.display_name} – {u.role_name}
                  </option>
                ))}
            </select>
          )}
        </Field>
        <ErrorBox error={save.error} />
        <button disabled={save.isPending}>Übernehmen</button>
      </form>
    </Dialog>
  );
}

const useRoles = () =>
  useQuery({
    queryKey: ["roles", "options"],
    queryFn: () => api.get<RoleOption[]>("/api/sys/roles/options"),
  });

function Edit({ user, onClose, onDone }: FormProps & { user: Account }) {
  const roles = useRoles();
  const [form, setForm] = useState({
    display_name: user.display_name,
    email: user.email,
    role: user.role,
    active: user.active,
  });
  const [confirmName, setConfirmName] = useState("");
  const local = user.source === "local";
  const path = "/api/sys/users/" + user.id;
  const save = useAction(
    () => api.put(path, form),
    ["users", "roles"],
    () => onDone(`Konto ${user.username} gespeichert.`),
  );
  const password = useAction(() => api.post<{ password: string }>(path + "/reset-password"), ["users"]);
  const mfa = useAction(() => api.post(path + "/reset-mfa"), ["users"]);
  const convert = useAction(
    () => api.post(path + "/convert-ad", { confirm_username: confirmName }),
    ["users"],
    () => onDone(`${user.username} meldet sich jetzt über das AD an. Bitte Rolle neu zuweisen.`),
  );
  const isSys = roles.data?.find((r) => r.id === user.role)?.area === "sys";
  return (
    <Dialog title={`Konto ${user.username}`} onClose={onClose}>
      <form
        className="form"
        onSubmit={(e) => {
          e.preventDefault();
          save.mutate();
        }}
      >
        {local ? (
          <>
            <Field label="Anzeigename">
              {(ids) => (
                <input
                  {...ids}
                  required
                  maxLength={128}
                  value={form.display_name}
                  onChange={(e) => setForm({ ...form, display_name: e.target.value })}
                />
              )}
            </Field>
            <Field label="E-Mail-Adresse">
              {(ids) => (
                <input
                  {...ids}
                  type="email"
                  maxLength={254}
                  value={form.email}
                  onChange={(e) => setForm({ ...form, email: e.target.value })}
                />
              )}
            </Field>
          </>
        ) : (
          <p className="muted">
            {user.display_name}
            {user.email && `, ${user.email}`}. Name und E-Mail-Adresse kommen aus dem AD.
          </p>
        )}
        <Field label="Rolle" hint={local ? undefined : "Sys-Rollen sind nur für lokale Konten möglich."}>
          {(ids) => (
            <select {...ids} value={form.role} onChange={(e) => setForm({ ...form, role: e.target.value })}>
              {(
                roles.data ?? [
                  { id: user.role, name: user.role_name, area: "work", grantable: true } as RoleOption,
                ]
              )
                .filter((r) => local || r.area === "work" || r.id === "none")
                .map((r) => (
                  <option key={r.id} value={r.id} disabled={!r.grantable}>
                    {r.name}
                    {r.area === "sys" && r.id !== "none" ? " (Sys)" : ""}
                  </option>
                ))}
            </select>
          )}
        </Field>
        <Check
          label="Konto ist aktiv"
          hint="Sperren oder Rollenwechsel beendet alle Sitzungen dieses Kontos."
          checked={form.active}
          onChange={(e) => setForm({ ...form, active: e.target.checked })}
        />
        <ErrorBox error={save.error ?? roles.error} />
        <button disabled={save.isPending}>Speichern</button>
      </form>
      {local && (
        <section className="subsection">
          <h3>Anmeldung</h3>
          <div className="button-row">
            <button className="secondary" disabled={password.isPending} onClick={() => password.mutate()}>
              Passwort zurücksetzen
            </button>
            <button className="secondary" disabled={mfa.isPending || !user.mfa} onClick={() => mfa.mutate()}>
              Zwei-Faktor zurücksetzen
            </button>
          </div>
          <ErrorBox error={password.error ?? mfa.error} />
          {password.data && (
            <div className="success" role="status">
              Einmaliges Startpasswort: <code>{password.data.password}</code>
              <br />
              Es wird nur jetzt angezeigt und muss bei der nächsten Anmeldung geändert werden.
            </div>
          )}
          {mfa.isSuccess && (
            <Success>Der zweite Faktor wird bei der nächsten Anmeldung neu eingerichtet.</Success>
          )}
        </section>
      )}
      {local && !isSys && (
        <details className="subsection">
          <summary>Auf AD-Anmeldung umstellen</summary>
          <form
            className="form"
            onSubmit={(e) => {
              e.preventDefault();
              convert.mutate();
            }}
          >
            <p>
              Das gleichnamige AD-Konto übernimmt dieses Konto. Lokales Passwort, zweiter Faktor und die
              bisherige Rolle werden entfernt.
            </p>
            <Field label="Benutzername zur Bestätigung">
              {(ids) => (
                <input {...ids} value={confirmName} onChange={(e) => setConfirmName(e.target.value)} />
              )}
            </Field>
            <ErrorBox error={convert.error} />
            <button className="danger" disabled={convert.isPending || confirmName !== user.username}>
              Umstellen
            </button>
          </form>
        </details>
      )}
    </Dialog>
  );
}
