import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { api } from "../../client";
import { useSession } from "../../session";
import { Check, ErrorBox, Field, Outcome, PageHead, Table, useAction } from "../../ui";

type Entry = { principal: string; kvno: number; enctype: number; enctype_name: string; strong: boolean };
type Config = {
  enabled: boolean;
  realm: string;
  auto_login: boolean;
  revision: number;
  active: boolean;
  service_principal: string;
  entries: Entry[];
  problems: string[];
};

export default function KerberosPage() {
  const { data, error, refetch, isFetching } = useQuery({
    queryKey: ["kerberos"],
    queryFn: () => api.get<Config>("/api/sys/kerberos"),
  });
  return (
    <>
      <PageHead
        title="Windows-Anmeldung"
        intro="Anmeldung ohne Passworteingabe an Domänen-PCs und Terminalservern (Kerberos). Es gelten dieselbe Zugangsgruppe und dieselben Rollen wie bei der AD-Anmeldung."
      />
      <ErrorBox error={error} />
      {data && (
        <>
          <Form data={data} />
          <section className="card">
            <h2>Keytab-Status</h2>
            <p>
              <strong>
                {data.active ? "Windows-Anmeldung eingerichtet" : "Windows-Anmeldung nicht aktiv"}
              </strong>
            </p>
            <p>
              Erwarteter Dienstprinzipal:{" "}
              <code>{data.service_principal || "Realm noch nicht gespeichert"}</code>
            </p>
            <p className="muted">
              Die Keytab-Datei liegt ausschließlich als Docker-Secret auf dem Server. Hier erscheinen nur ihre
              Kenndaten.
            </p>
            {data.problems.length > 0 && (
              <ul className="alert">
                {data.problems.map((p) => (
                  <li key={p}>{p}</li>
                ))}
              </ul>
            )}
            {data.entries.length > 0 && (
              <Table label="Keytab-Einträge" head={["Dienstprinzipal", "KVNO", "Verschlüsselung", "Prüfung"]}>
                {data.entries.map((e, i) => (
                  <tr key={i}>
                    <td className="wrap">{e.principal}</td>
                    <td>{e.kvno}</td>
                    <td>
                      {e.enctype_name} ({e.enctype})
                    </td>
                    <td>{e.strong ? "In Ordnung" : "Nicht zulässig"}</td>
                  </tr>
                ))}
              </Table>
            )}
            <button className="secondary" disabled={isFetching} onClick={() => void refetch()}>
              Status aktualisieren
            </button>
          </section>
        </>
      )}
    </>
  );
}

function Form({ data }: { data: Config }) {
  const write = useSession().can("sys.kerberos.write");
  const [form, setForm] = useState({ enabled: data.enabled, realm: data.realm, auto_login: data.auto_login });
  const save = useAction(
    () => api.put("/api/sys/kerberos", { ...form, revision: data.revision }),
    ["kerberos"],
  );
  return (
    <section className="card">
      <h2>Kerberos (SPNEGO)</h2>
      <form
        className="form"
        onSubmit={(e) => {
          e.preventDefault();
          save.mutate();
        }}
      >
        <fieldset className="plain form" disabled={!write}>
          <Check
            label="Windows-Anmeldung aktivieren"
            checked={form.enabled}
            onChange={(e) => setForm({ ...form, enabled: e.target.checked })}
          />
          <Field label="Kerberos-Realm">
            {(ids) => (
              <input
                {...ids}
                maxLength={253}
                placeholder="FIRMA.LOCAL"
                value={form.realm}
                onChange={(e) => setForm({ ...form, realm: e.target.value.toUpperCase() })}
              />
            )}
          </Field>
          <Check
            label="Automatische Anmeldung versuchen"
            hint="Schlägt sie fehl, erscheint die normale Anmeldung."
            checked={form.auto_login}
            onChange={(e) => setForm({ ...form, auto_login: e.target.checked })}
          />
        </fieldset>
        <Outcome action={save}>Windows-Anmeldung gespeichert.</Outcome>
        {write && <button disabled={save.isPending}>Speichern</button>}
      </form>
    </section>
  );
}
