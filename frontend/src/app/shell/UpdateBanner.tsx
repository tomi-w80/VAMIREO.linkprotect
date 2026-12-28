import { useQuery } from "@tanstack/react-query";
import { api } from "../client";

/** Hinweis, wenn auf dem Server eine andere Version läuft – wichtig für die installierte App, die selten neu lädt. */
export function UpdateBanner() {
  const info = useQuery({
    queryKey: ["server-version"],
    queryFn: () => api.get<{ version: string }>("/api/info", { background: true }),
    refetchInterval: 5 * 60_000,
  });
  if (!info.data || info.data.version === __APP_VERSION__) return null;
  return (
    <div className="update-banner no-print" role="status">
      <span>
        Version {info.data.version} ist verfügbar. Bitte laden Sie die Seite neu, um sie zu verwenden.
      </span>
      <button className="secondary" onClick={() => window.location.reload()}>
        Jetzt neu laden
      </button>
    </div>
  );
}
