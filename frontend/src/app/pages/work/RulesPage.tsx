import { useState, type FormEvent } from "react";
import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { api, query, type Page } from "../../client";
import { ACTION_NAMES, fmtTime } from "../../format";
import { useSession } from "../../session";
import { Dialog, ErrorBox, Field, PageHead, Pager, StatusBadge, Success, Table, useAction } from "../../ui";
import { ACTION_STATUS, type Rule } from "./types";

type Open = { kind: "edit"; rule?: Rule } | { kind: "import" } | { kind: "delete"; rule: Rule };

export default function RulesPage() {
  const { can } = useSession();
  const [filter, setFilter] = useState({ action: "", domain: "", page: 1 });
  const [open, setOpen] = useState<Open | null>(null);
  const [done, setDone] = useState("");
  const { data, error } = useQuery({
    queryKey: ["rules", filter],
    queryFn: () => api.get<Page<Rule>>("/api/work/rules" + query(filter)),
    placeholderData: keepPreviousData,
  });
  const finish = (text: string) => {
    setOpen(null);
    setDone(text);
  };
  const show = (next: Open) => {
    setDone("");
    setOpen(next);
  };
  const remove = useAction(
    (rule: Rule) => api.delete("/api/work/rules/" + encodeURIComponent(rule.host)),
    ["rules", "links", "overview"],
    (_, rule) => finish(`Regel für ${rule.domain} gelöscht.`),
  );
  return (
    <>
      <PageHead
        title="Regeln"
        intro="Regeln gelten für genau eine Domain, nicht für Unterdomains. Eine Sperre hat immer Vorrang vor einer Freigabe."
      >
        {can("rule.write") && (
          <>
            <button onClick={() => show({ kind: "edit" })}>Regel anlegen</button>
            <button className="secondary" onClick={() => show({ kind: "import" })}>
              Sperrliste importieren
            </button>
          </>
        )}
      </PageHead>
      <form
        className="filters"
        onSubmit={(e: FormEvent<HTMLFormElement>) => {
          e.preventDefault();
          setFilter({
            ...filter,
            page: 1,
            domain: String(new FormData(e.currentTarget).get("domain")).trim(),
          });
        }}
      >
        <Field label="Wirkung">
          {(ids) => (
            <select
              {...ids}
              value={filter.action}
              onChange={(e) => setFilter({ ...filter, page: 1, action: e.target.value })}
            >
              <option value="">Alle</option>
              {Object.entries(ACTION_NAMES).map(([k, v]) => (
                <option key={k} value={k}>
                  {v}
                </option>
              ))}
            </select>
          )}
        </Field>
        <Field label="Domain enthält">
          {(ids) => <input {...ids} name="domain" type="search" maxLength={253} />}
        </Field>
        <button className="secondary">Filtern</button>
      </form>
      <ErrorBox error={error} />
      {done && <Success>{done}</Success>}
      {data && (
        <section className="card">
          {data.items.length ? (
            <Table
              label="Domain-Regeln"
              head={["Domain", "Wirkung", "Angelegt", "Gültig bis", ...(can("rule.write") ? ["Aktion"] : [])]}
            >
              {data.items.map((r) => (
                <tr key={r.host}>
                  <td>
                    <strong>{r.domain}</strong>
                    {r.note && <small>{r.note}</small>}
                  </td>
                  <td>
                    <StatusBadge status={ACTION_STATUS[r.action]} />
                  </td>
                  <td>
                    {fmtTime(r.created_at)}
                    {r.created_by && <small>{r.created_by}</small>}
                  </td>
                  <td>{r.expires_at ? fmtTime(r.expires_at) : "unbefristet"}</td>
                  {can("rule.write") && (
                    <td>
                      <div className="button-row">
                        <button className="secondary" onClick={() => show({ kind: "edit", rule: r })}>
                          Ändern<span className="sr-only">{r.domain}</span>
                        </button>
                        <button className="secondary" onClick={() => show({ kind: "delete", rule: r })}>
                          Löschen<span className="sr-only">{r.domain}</span>
                        </button>
                      </div>
                    </td>
                  )}
                </tr>
              ))}
            </Table>
          ) : (
            <p>Keine Regeln für diese Auswahl.</p>
          )}
          <Pager data={data} onPage={(page) => setFilter({ ...filter, page })} />
        </section>
      )}
      {open?.kind === "edit" && <RuleForm rule={open.rule} onClose={() => setOpen(null)} onDone={finish} />}
      {open?.kind === "import" && <Import onClose={() => setOpen(null)} />}
      {open?.kind === "delete" && (
        <Dialog title="Regel löschen" onClose={() => setOpen(null)}>
          <p>
            Die Regel für <strong>{open.rule.domain}</strong> wird gelöscht. Links dieser Domain sind danach
            ohne Einzelentscheidung angehalten.
          </p>
          <ErrorBox error={remove.error} />
          <button className="danger" disabled={remove.isPending} onClick={() => remove.mutate(open.rule)}>
            Regel löschen
          </button>
        </Dialog>
      )}
    </>
  );
}

function RuleForm({
  rule,
  onClose,
  onDone,
}: {
  rule?: Rule;
  onClose: () => void;
  onDone: (text: string) => void;
}) {
  const [form, setForm] = useState({
    host: rule?.host ?? "",
    action: rule?.action ?? ("deny" as Rule["action"]),
    note: rule?.note ?? "",
    days: "",
  });
  const save = useAction(
    () => api.put<Rule>("/api/work/rules", { ...form, days: form.days ? Number(form.days) : null }),
    ["rules", "links", "overview"],
    (saved) => onDone(`Regel für ${saved.domain} gespeichert.`),
  );
  return (
    <Dialog title={rule ? "Regel ändern" : "Regel anlegen"} onClose={onClose}>
      <form
        className="form"
        onSubmit={(e) => {
          e.preventDefault();
          save.mutate();
        }}
      >
        <Field label="Domain" hint="Genau diese Domain, ohne https:// und ohne Pfad.">
          {(ids) => (
            <input
              {...ids}
              required
              readOnly={!!rule}
              maxLength={253}
              value={form.host}
              onChange={(e) => setForm({ ...form, host: e.target.value })}
            />
          )}
        </Field>
        <Field label="Wirkung">
          {(ids) => (
            <select
              {...ids}
              value={form.action}
              onChange={(e) => setForm({ ...form, action: e.target.value as Rule["action"] })}
            >
              <option value="deny">Sperren</option>
              <option value="allow">Freigeben (alle Adressen dieser Domain)</option>
            </select>
          )}
        </Field>
        {form.action === "allow" && (
          <p className="notice-box">
            Auf vielen Domains können beliebige Personen Inhalte ablegen. Geben Sie nur Domains frei, deren
            Betreiber Sie kennen.
          </p>
        )}
        <Field label="Gültig für (Tage)" hint="Leer lassen für eine unbefristete Regel.">
          {(ids) => (
            <input
              {...ids}
              type="number"
              min={1}
              max={3650}
              value={form.days}
              onChange={(e) => setForm({ ...form, days: e.target.value })}
            />
          )}
        </Field>
        <Field label="Notiz (optional)">
          {(ids) => (
            <input
              {...ids}
              maxLength={300}
              value={form.note}
              onChange={(e) => setForm({ ...form, note: e.target.value })}
            />
          )}
        </Field>
        <ErrorBox error={save.error} />
        <button disabled={save.isPending}>Speichern</button>
      </form>
    </Dialog>
  );
}

const MAX_IMPORT = 5000;

/** Eine Domain je Zeile; auch das verbreitete hosts-Format („0.0.0.0 domain“) und Kommentare mit #. */
export function parseHosts(text: string): string[] {
  const found = text
    .split(/\r?\n/)
    .map((line) => line.replace(/#.*/, "").trim().split(/\s+/).pop() ?? "")
    .filter(Boolean);
  return [...new Set(found)];
}

function Import({ onClose }: { onClose: () => void }) {
  const [text, setText] = useState("");
  const [note, setNote] = useState("");
  const hosts = parseHosts(text);
  const run = useAction(
    () =>
      api.post<{ added: number; existing: number; invalid: number }>("/api/work/rules/import", {
        hosts,
        note,
      }),
    ["rules", "links", "overview"],
  );
  return (
    <Dialog title="Sperrliste importieren" onClose={onClose}>
      <form
        className="form"
        onSubmit={(e) => {
          e.preventDefault();
          run.mutate();
        }}
      >
        <p>
          Alle Domains der Liste werden gesperrt. Bestehende Regeln bleiben unverändert. Es findet keine
          Abfrage bei externen Diensten statt.
        </p>
        <Field label="Datei auswählen (Text, optional)">
          {(ids) => (
            <input
              {...ids}
              type="file"
              accept=".txt,.csv,text/plain"
              onChange={(e) => void e.target.files?.[0]?.text().then(setText)}
            />
          )}
        </Field>
        <Field
          label="Domains, eine je Zeile"
          hint={`${hosts.length} Domains erkannt, höchstens ${MAX_IMPORT} je Import.`}
        >
          {(ids) => (
            <textarea
              {...ids}
              rows={8}
              value={text}
              onChange={(e) => setText(e.target.value)}
              onPaste={(e) => {
                // Chromium braucht für das Einfügen tausender Zeilen Minuten; der Wert ist sofort gesetzt.
                const pasted = e.clipboardData.getData("text/plain");
                if (pasted.length < 5000) return;
                e.preventDefault();
                const { selectionStart, selectionEnd } = e.currentTarget;
                setText(text.slice(0, selectionStart) + pasted + text.slice(selectionEnd));
              }}
            />
          )}
        </Field>
        <Field label="Notiz, z. B. Quelle der Liste (optional)">
          {(ids) => <input {...ids} maxLength={300} value={note} onChange={(e) => setNote(e.target.value)} />}
        </Field>
        <ErrorBox error={run.error} />
        {run.data && (
          <Success>
            {run.data.added} neu gesperrt, {run.data.existing} bereits vorhanden, {run.data.invalid} ungültig
            und übersprungen.
          </Success>
        )}
        <button disabled={run.isPending || !hosts.length || hosts.length > MAX_IMPORT}>
          Domains sperren
        </button>
      </form>
    </Dialog>
  );
}
