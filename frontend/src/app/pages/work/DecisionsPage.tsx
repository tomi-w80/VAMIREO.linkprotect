import { useState } from "react";
import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { api, type Page } from "../../client";
import { fmtTime } from "../../format";
import { useSession } from "../../session";
import { Dialog, ErrorBox, PageHead, Pager, StatusBadge, Table, useAction } from "../../ui";
import { ACTION_STATUS, type Decision } from "./types";

export default function DecisionsPage() {
  const { can } = useSession();
  const [page, setPage] = useState(1);
  const [selected, setSelected] = useState<Decision | null>(null);
  const { data, error } = useQuery({
    queryKey: ["decisions", page],
    queryFn: () => api.get<Page<Decision>>("/api/work/decisions?page=" + page),
    placeholderData: keepPreviousData,
  });
  const revoke = useAction(
    (id: string) => api.delete("/api/work/decisions/" + id),
    ["decisions", "links", "overview"],
    () => setSelected(null),
  );
  return (
    <>
      <PageHead
        title="Freigaben"
        intro="Wirksame Entscheidungen zu einzelnen Adressen. Freigaben enden automatisch; danach ist der Link wieder angehalten."
      />
      <ErrorBox error={error} />
      {data && (
        <section className="card">
          {data.items.length ? (
            <Table
              label="Entscheidungen"
              head={[
                "Ziel-Domain",
                "Entscheidung",
                "Entschieden",
                "Gültig bis",
                ...(can("link.decide") ? ["Aktion"] : []),
              ]}
            >
              {data.items.map((d) => (
                <tr key={d.id}>
                  <td>
                    <strong>{d.domain}</strong>
                    {d.note && <small>{d.note}</small>}
                  </td>
                  <td>
                    <StatusBadge status={ACTION_STATUS[d.action]} />
                  </td>
                  <td>
                    {fmtTime(d.created_at)}
                    {d.decided_by && <small>{d.decided_by}</small>}
                  </td>
                  <td>{d.expires_at ? fmtTime(d.expires_at) : "unbefristet"}</td>
                  {can("link.decide") && (
                    <td>
                      <button className="secondary" onClick={() => setSelected(d)}>
                        Widerrufen<span className="sr-only">{d.domain}</span>
                      </button>
                    </td>
                  )}
                </tr>
              ))}
            </Table>
          ) : (
            <p>Keine wirksamen Entscheidungen.</p>
          )}
          <Pager data={data} onPage={setPage} />
        </section>
      )}
      {selected && (
        <Dialog title="Entscheidung widerrufen" onClose={() => setSelected(null)}>
          <p>
            Die Entscheidung für eine Adresse auf <strong>{selected.domain}</strong> wird aufgehoben. Der Link
            ist danach wieder angehalten, sofern keine Domain-Regel gilt.
          </p>
          <ErrorBox error={revoke.error} />
          <button className="danger" disabled={revoke.isPending} onClick={() => revoke.mutate(selected.id)}>
            Widerrufen
          </button>
        </Dialog>
      )}
    </>
  );
}
