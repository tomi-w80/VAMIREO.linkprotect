import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { api } from "../../client";
import { useSession } from "../../session";
import { Check, ErrorBox, Field, Outcome, PageHead, Success, useAction } from "../../ui";

type Config = {
  enabled: boolean;
  host: string;
  security: "ldaps" | "starttls";
  base_dn: string;
  bind_dn: string;
  access_group_dn: string;
  ca_certificates_pem: string;
  revision: number;
  has_bind_password: boolean;
};
type Result = { server: string; tls_version: string | null };

export default function LdapPage() {
  const { data, error } = useQuery({ queryKey: ["ldap"], queryFn: () => api.get<Config>("/api/sys/ldap") });
  return (
    <>
      <PageHead
        title="Verzeichnisdienst (LDAP)"
        intro="Anmeldung mit Active-Directory-Konten über LDAPS oder STARTTLS. Lokale Administratorkonten bleiben unabhängig nutzbar."
      />
      <ErrorBox error={error} />
      {data && (
        <div className="grid-2">
          <Form data={data} />
          <section className="card">
            <h2>Zugangsregeln</h2>
            <ul>
              <li>
                Das Zertifikat des Domänencontrollers wird immer geprüft. Das lässt sich nicht abschalten.
              </li>
              <li>
                Nur Mitglieder der Zugangsgruppe können sich anmelden, auch über verschachtelte Gruppen.
              </li>
              <li>Konten werden dauerhaft über ihre AD-Kennung zugeordnet, nicht über den Namen.</li>
              <li>Neue Konten haben keine Rechte. Rollen werden in dieser Anwendung vergeben.</li>
              <li>Bestehende AD-Sitzungen werden spätestens nach 15 Minuten erneut im AD geprüft.</li>
              <li>Jede Änderung hier beendet alle AD-Sitzungen.</li>
              <li>Passwörter der Mitarbeitenden werden nicht gespeichert.</li>
            </ul>
          </section>
        </div>
      )}
    </>
  );
}

function Form({ data }: { data: Config }) {
  const write = useSession().can("sys.ldap.write");
  const [form, setForm] = useState(data);
  const [password, setPassword] = useState("");
  const [remove, setRemove] = useState(false);
  const payload = () => {
    const { has_bind_password: _, ...body } = form;
    return { ...body, bind_password: remove ? "" : password || null };
  };
  const test = useAction(() => api.post<Result>("/api/sys/ldap/test", payload()));
  const save = useAction(
    () => api.put<Config>("/api/sys/ldap", payload()),
    ["ldap"],
    (saved) => {
      setForm(saved);
      setPassword("");
      setRemove(false);
    },
  );
  const set = (values: Partial<Config>) => {
    setForm({ ...form, ...values });
    test.reset();
  };
  const text = (
    key: "host" | "base_dn" | "bind_dn" | "access_group_dn",
    label: string,
    max: number,
    example: string,
    hint?: string,
  ) => (
    <Field label={label} hint={hint}>
      {(ids) => (
        <input
          {...ids}
          maxLength={max}
          placeholder={example}
          value={form[key]}
          onChange={(e) => set({ [key]: e.target.value })}
        />
      )}
    </Field>
  );
  return (
    <section className="card">
      <h2>Verbindung</h2>
      <form
        className="form"
        onSubmit={(e) => {
          e.preventDefault();
          save.mutate();
        }}
      >
        <fieldset className="plain form" disabled={!write}>
          <Check
            label="AD-Anmeldung aktivieren"
            checked={form.enabled}
            onChange={(e) => set({ enabled: e.target.checked })}
          />
          {text("host", "Domänencontroller (DNS-Name)", 253, "dc01.example.org")}
          <Field label="Verbindungsart">
            {(ids) => (
              <select
                {...ids}
                value={form.security}
                onChange={(e) => set({ security: e.target.value as Config["security"] })}
              >
                <option value="ldaps">LDAPS (TCP 636)</option>
                <option value="starttls">STARTTLS (TCP 389)</option>
              </select>
            )}
          </Field>
          {text("base_dn", "Base-DN", 1024, "DC=example,DC=org")}
          {text(
            "bind_dn",
            "Dienstkonto (nur Leserechte)",
            1024,
            "dienst@example.org",
            "name@domäne, DOMÄNE\\name oder vollständiger Bind-DN.",
          )}
          <Field
            label="Bind-Passwort"
            hint={data.has_bind_password ? "Gespeichert. Leer lassen, um es beizubehalten." : undefined}
          >
            {(ids) => (
              <input
                {...ids}
                type="password"
                autoComplete="new-password"
                maxLength={1024}
                disabled={remove}
                value={password}
                onChange={(e) => {
                  setPassword(e.target.value);
                  test.reset();
                }}
              />
            )}
          </Field>
          {data.has_bind_password && (
            <Check
              label="Gespeichertes Bind-Passwort entfernen"
              checked={remove}
              onChange={(e) => {
                setRemove(e.target.checked);
                setPassword("");
              }}
            />
          )}
          {text(
            "access_group_dn",
            "Zugangsgruppe (genau ein Gruppen-DN)",
            1024,
            "CN=Linkprotect,DC=example,DC=org",
          )}
          <Field label="Eigene CA-Zertifikate (PEM, optional)">
            {(ids) => (
              <textarea
                {...ids}
                rows={5}
                maxLength={65536}
                value={form.ca_certificates_pem}
                onChange={(e) => set({ ca_certificates_pem: e.target.value })}
              />
            )}
          </Field>
        </fieldset>
        <ErrorBox error={test.error} />
        {test.data && (
          <Success>
            Verbindung erfolgreich: {test.data.server}, {test.data.tls_version ?? "TLS"}. Base-DN und
            Zugangsgruppe gefunden.
          </Success>
        )}
        <Outcome action={save}>Konfiguration gespeichert.</Outcome>
        {write && (
          <div className="button-row">
            <button
              type="button"
              className="secondary"
              disabled={test.isPending}
              onClick={() => test.mutate()}
            >
              {test.isPending ? "Wird geprüft…" : "Verbindung testen"}
            </button>
            <button disabled={save.isPending}>Speichern</button>
          </div>
        )}
      </form>
    </section>
  );
}
