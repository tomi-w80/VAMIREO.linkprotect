import { useState, type FormEvent } from "react";
import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { useSearchParams } from "react-router-dom";
import { api, query, type Page } from "../../client";
import { fmtTime, STATUS_NAMES } from "../../format";
import { useSession } from "../../session";
import {
  Dialog,
  ErrorBox,
  Field,
  Outcome,
  PageHead,
  Pager,
  StatusBadge,
  Success,
  Table,
  useAction,
} from "../../ui";
import type { Overview, WorkLink } from "./types";

export default function LinksPage() {
  const { can } = useSession();
  const [params, setParams] = useSearchParams();
  const status = params.get("status") ?? "";
  const domain = params.get("domain") ?? "";
  const page = Number(params.get("seite")) || 1;
  const [selected, setSelected] = useState<WorkLink | null>(null);
  const [done, setDone] = useState("");
  const { data, error, refetch, isFetching } = useQuery({
    queryKey: ["links", status, domain, page],
    queryFn: () => api.get<Page<WorkLink>>("/api/work/links" + query({ status, domain, page })),
    placeholderData: keepPreviousData,
  });
  const show = (next: Record<string, string>) => {
    setDone("");
    const merged = new URLSearchParams(params);
    merged.delete("seite");
    for (const [k, v] of Object.entries(next)) {
      if (v) merged.set(k, v);
      else merged.delete(k);
    }
    setParams(merged);
  };
  return (
    <>
      <PageHead
        title="Links"
        intro="Geschützte Links aus eingegangenen E-Mails. Die Zielseite wird bei der Prüfung nie automatisch aufgerufen."
      >
        <button className="secondary" disabled={isFetching} onClick={() => void refetch()}>
          Aktualisieren
        </button>
      </PageHead>
      <form
        key={domain}
        className="filters"
        onSubmit={(e: FormEvent<HTMLFormElement>) => {
          e.preventDefault();
          show({ domain: String(new FormData(e.currentTarget).get("domain")).trim() });
        }}
      >
        <Field label="Status">
          {(ids) => (
            <select {...ids} value={status} onChange={(e) => show({ status: e.target.value })}>
              <option value="">Alle</option>
              {Object.entries(STATUS_NAMES).map(([k, v]) => (
                <option key={k} value={k}>
                  {v}
                </option>
              ))}
            </select>
          )}
        </Field>
        <Field label="Domain enthält">
          {(ids) => <input {...ids} name="domain" type="search" defaultValue={domain} maxLength={253} />}
        </Field>
        <button className="secondary">Filtern</button>
      </form>
      <ErrorBox error={error} />
      {done && <Success>{done}</Success>}
      {data && (
        <section className="card">
          {data.items.length ? (
            <Table label="Links" head={["Ziel-Domain", "Status", "Angefragt", "Ablauf", "Aktion"]}>
              {data.items.map((l) => (
                <tr key={l.id}>
                  <td>
                    <strong>{l.domain}</strong>
                    {!l.secure && <small>Unverschlüsselt (HTTP), nicht freigabefähig</small>}
                  </td>
                  <td>
                    <StatusBadge status={l.status} />
                  </td>
                  <td>
                    {l.requested_at && l.status === "requested" ? fmtTime(l.requested_at) : "–"}
                    {l.requested_by.length > 0 && <small>{l.requested_by.join(", ")}</small>}
                  </td>
                  <td>{fmtTime(l.expires_at)}</td>
                  <td>
                    {can("link.inspect") || can("link.decide") ? (
                      <button className="secondary" onClick={() => setSelected(l)}>
                        Prüfen<span className="sr-only">{l.domain}</span>
                      </button>
                    ) : (
                      "–"
                    )}
                  </td>
                </tr>
              ))}
            </Table>
          ) : (
            <p>Keine Links für diese Auswahl.</p>
          )}
          <Pager data={data} onPage={(n) => show({ seite: String(n) })} />
        </section>
      )}
      {selected && (
        <Review
          link={selected}
          onClose={() => setSelected(null)}
          onDone={(text) => {
            setSelected(null);
            setDone(text);
          }}
        />
      )}
    </>
  );
}

function Review({
  link,
  onClose,
  onDone,
}: {
  link: WorkLink;
  onClose: () => void;
  onDone: (text: string) => void;
}) {
  const { can } = useSession();
  const [days, setDays] = useState("");
  const [note, setNote] = useState("");
  const limits = useQuery({
    queryKey: ["overview"],
    queryFn: () => api.get<Overview>("/api/work/overview"),
  }).data?.approval_days;
  const inspect = useAction(() => api.post<{ url: string }>(`/api/work/links/${link.id}/inspect`));
  const copy = useAction((url: string) =>
    navigator.clipboard.writeText(url).catch(() => {
      throw new Error("Kopieren nicht möglich. Bitte die Adresse von Hand markieren.");
    }),
  );
  const decide = useAction(
    (decision: "approve" | "deny") =>
      api.post(`/api/work/links/${link.id}/decision`, {
        decision,
        note,
        days: decision === "approve" && days ? Number(days) : null,
      }),
    ["links", "overview", "decisions"],
    (_, decision) => onDone(`${link.domain} wurde ${decision === "approve" ? "freigegeben" : "gesperrt"}.`),
  );
  return (
    <Dialog title="Link prüfen" onClose={onClose}>
      <p>
        <strong>{link.domain}</strong> <StatusBadge status={link.status} />
      </p>
      {link.requested_by.length > 0 && <p>Angefragt von: {link.requested_by.join(", ")}</p>}
      {can("link.inspect") && !inspect.data && (
        <>
          <p className="muted">
            Die vollständige Adresse kann vertrauliche Angaben enthalten. Der Abruf wird protokolliert.
          </p>
          <button className="secondary" disabled={inspect.isPending} onClick={() => inspect.mutate()}>
            Vollständige Adresse anzeigen
          </button>
        </>
      )}
      {inspect.data && (
        <>
          <p className="target-url">{inspect.data.url}</p>
          <button className="secondary" onClick={() => copy.mutate(inspect.data.url)}>
            Adresse kopieren
          </button>
          <Outcome action={copy}>Adresse kopiert.</Outcome>
          <p className="muted">
            Diese Adresse führt direkt zum Ziel, ohne Schutz durch das Portal. Öffnen Sie sie nur in einer
            dafür vorgesehenen Umgebung.
          </p>
        </>
      )}
      <ErrorBox error={inspect.error} />
      {can("link.decide") && (
        <form
          className="form"
          onSubmit={(e) => {
            e.preventDefault();
            decide.mutate("approve");
          }}
        >
          <Field label="Notiz (optional)" hint="Bitte keine personenbezogenen Daten eintragen.">
            {(ids) => (
              <input {...ids} value={note} maxLength={300} onChange={(e) => setNote(e.target.value)} />
            )}
          </Field>
          <Field
            label="Freigabe für (Tage)"
            hint={
              limits &&
              `Ohne Angabe gelten ${limits.default} Tage, höchstens ${limits.max}. Eine Sperre gilt unbefristet.`
            }
          >
            {(ids) => (
              <input
                {...ids}
                type="number"
                min={1}
                max={limits?.max}
                placeholder={limits && String(limits.default)}
                value={days}
                onChange={(e) => setDays(e.target.value)}
              />
            )}
          </Field>
          <p className="muted">
            Die Entscheidung gilt für genau diese Adresse in allen E-Mails. Eine Freigabe ist keine Garantie
            für sichere Inhalte.
          </p>
          <ErrorBox error={decide.error} />
          <div className="button-row">
            <button disabled={decide.isPending || !link.secure}>Freigeben</button>
            <button
              type="button"
              className="danger"
              disabled={decide.isPending}
              onClick={() => decide.mutate("deny")}
            >
              Sperren
            </button>
          </div>
        </form>
      )}
    </Dialog>
  );
}
