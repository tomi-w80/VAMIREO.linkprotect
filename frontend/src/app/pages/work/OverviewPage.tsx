import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { api } from "../../client";
import { fmtNumber } from "../../format";
import { useSession } from "../../session";
import { ErrorBox, PageHead } from "../../ui";
import type { Overview } from "./types";

export default function OverviewPage() {
  const { can } = useSession();
  const { data, error } = useQuery({
    queryKey: ["overview"],
    queryFn: () => api.get<Overview>("/api/work/overview"),
  });
  const tiles: [string, number, string, string][] = data
    ? [
        ["Offene Anfragen", data.status.requested, "/links?status=requested", "warten auf eine Entscheidung"],
        ["Freigegebene Links", data.status.approved, "/links?status=approved", "können geöffnet werden"],
        ["Gesperrte Links", data.status.blocked, "/links?status=blocked", "durch Regel oder Entscheidung"],
        [
          "Nicht freigegebene Links",
          data.status.review,
          "/links?status=review",
          "bleiben bis zur Prüfung angehalten",
        ],
        ["Freigaben, die bald enden", data.expiring_approvals, "/freigaben", "in den nächsten drei Tagen"],
        ...(can("rule.read")
          ? [["Domain-Regeln", data.rules, "/regeln", "derzeit wirksam"] as [string, number, string, string]]
          : []),
      ]
    : [];
  return (
    <>
      <PageHead
        title="Übersicht"
        intro="Stand der geschützten Links. Unbekannte Links bleiben immer gesperrt."
      />
      <ErrorBox error={error} />
      {!data && !error && <p role="status">Lädt…</p>}
      <ul className="tiles">
        {tiles.map(([label, value, to, hint]) => (
          <li key={label}>
            <Link to={to} className="card tile">
              <span>{label}</span>
              <strong>{fmtNumber(value)}</strong>
              <small>{hint}</small>
            </Link>
          </li>
        ))}
      </ul>
    </>
  );
}
