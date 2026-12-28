import { useState, type FormEvent } from "react";
import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { api, query, type Page } from "../client";
import { detailLines, subjectName, eventName, fmtTime } from "../format";
import { ErrorBox, Field, Pager, Table } from "../ui";

type Row = {
  id: number;
  event: string;
  subject: string;
  actor: string | null;
  details: Record<string, unknown> | null;
  created_at: string;
};
const EMPTY = { event: "", actor: "", since: "", until: "", page: 1 };
const DAY = 86_400_000;

/** Beginn des gewählten Kalendertags als Zeitpunkt; „bis“ schließt den Tag ein. */
const start = (day: string, plusDays = 0) =>
  day ? new Date(new Date(day + "T00:00").getTime() + plusDays * DAY).toISOString() : "";

/** Gemeinsame Anzeige für Audit-Protokoll (Sys) und fachliches Protokoll. */
export function AuditLog({ source }: { source: string }) {
  const [filter, setFilter] = useState(EMPTY);
  const { data, error } = useQuery({
    queryKey: ["audit", source, filter],
    queryFn: () =>
      api.get<Page<Row> & { events: string[] }>(
        source + query({ ...filter, since: start(filter.since), until: start(filter.until, 1) }),
      ),
    placeholderData: keepPreviousData,
  });
  return (
    <>
      <form
        className="filters"
        onSubmit={(e: FormEvent<HTMLFormElement>) => {
          e.preventDefault();
          const form = new FormData(e.currentTarget);
          const value = (name: string) => String(form.get(name) ?? "").trim();
          setFilter({
            event: value("event"),
            actor: value("actor"),
            since: value("since"),
            until: value("until"),
            page: 1,
          });
        }}
        onReset={() => setFilter(EMPTY)}
      >
        <Field label="Von">{(ids) => <input {...ids} type="date" name="since" />}</Field>
        <Field label="Bis">{(ids) => <input {...ids} type="date" name="until" />}</Field>
        <Field label="Aktion">
          {(ids) => (
            <select {...ids} name="event">
              <option value="">Alle</option>
              {data?.events
                .map((e) => [e, eventName(e)] as const)
                .sort((a, b) => a[1].localeCompare(b[1], "de"))
                .map(([value, label]) => (
                  <option key={value} value={value}>
                    {label}
                  </option>
                ))}
            </select>
          )}
        </Field>
        <Field label="Ausgeführt von">
          {(ids) => <input {...ids} type="search" name="actor" maxLength={64} />}
        </Field>
        <button className="secondary">Filtern</button>
        <button className="secondary" type="reset">
          Zurücksetzen
        </button>
      </form>
      <ErrorBox error={error} />
      {data && (
        <section className="card">
          {data.items.length ? (
            <Table
              label="Protokoll"
              head={["Zeitpunkt", "Aktion", "Betrifft", "Ausgeführt von", "Einzelheiten"]}
            >
              {data.items.map((r) => (
                <tr key={r.id}>
                  <td className="nowrap">{fmtTime(r.created_at)}</td>
                  <td>{eventName(r.event)}</td>
                  <td className="wrap">{subjectName(r.subject)}</td>
                  <td>{r.actor ?? "System oder unbekannt"}</td>
                  <td className="wrap">
                    {detailLines(r.details).map((line) => (
                      <div key={line}>{line}</div>
                    ))}
                  </td>
                </tr>
              ))}
            </Table>
          ) : (
            <p>Keine Einträge für diese Auswahl.</p>
          )}
          <Pager data={data} onPage={(page) => setFilter({ ...filter, page })} />
        </section>
      )}
    </>
  );
}
