import { useQuery } from "@tanstack/react-query";
import { api } from "../../client";
import { fmtTime } from "../../format";
import { ErrorBox, PageHead, StatusBadge, Table } from "../../ui";
import type { LinkStatus } from "./types";

type Request = {
  id: string;
  domain: string;
  status: LinkStatus;
  requested_at: string;
  expires_at: string;
  portal_url: string;
};

export default function RequestsPage() {
  const { data, error } = useQuery({
    queryKey: ["requests"],
    queryFn: () => api.get<Request[]>("/api/me/requests"),
  });
  return (
    <>
      <PageHead
        title="Meine Anfragen"
        intro="Links, deren Prüfung Sie angefragt haben. Damit eine Anfrage hier erscheint, müssen Sie beim Anfragen angemeldet sein."
      />
      <ErrorBox error={error} />
      {data && (
        <section className="card">
          {data.length ? (
            <Table
              label="Meine Anfragen"
              head={["Ziel-Domain", "Status", "Angefragt", "Verfügbar bis", "Aktion"]}
            >
              {data.map((r) => (
                <tr key={r.id}>
                  <td>
                    <strong>{r.domain}</strong>
                  </td>
                  <td>
                    <StatusBadge status={r.status} />
                  </td>
                  <td>{fmtTime(r.requested_at)}</td>
                  <td>{fmtTime(r.expires_at)}</td>
                  <td>
                    <a
                      className="button secondary"
                      href={r.portal_url}
                      target="_blank"
                      rel="noopener noreferrer"
                    >
                      Zum Linkschutz<span className="sr-only">{r.domain} (neuer Tab)</span>
                    </a>
                  </td>
                </tr>
              ))}
            </Table>
          ) : (
            <p>Sie haben derzeit keine offenen oder entschiedenen Anfragen.</p>
          )}
        </section>
      )}
    </>
  );
}
