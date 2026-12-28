import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { BrandLogo, useBranding } from "../shared/branding";
import { getToken, messages, post, type LinkStatus } from "./api";

export default function App() {
  const token = getToken(window.location.hash);
  const { data: branding } = useBranding();
  const [confirm, setConfirm] = useState(false);
  const [cancelled, setCancelled] = useState(false);
  const client = useQueryClient();
  // Never use the bearer token as a query key or persist it in storage.
  const key = ["link-status"];
  const status = useQuery({
    queryKey: key,
    queryFn: () => post<LinkStatus>("status", token!),
    enabled: !!token && !cancelled,
  });
  const review = useMutation({
    mutationFn: () => post<LinkStatus>("review", token!),
    onSuccess: (data) => client.setQueryData(key, data),
  });
  const release = useMutation({
    mutationFn: () => post<{ url: string }>("release", token!),
    onSuccess: (data) => {
      const url = new URL(data.url);
      if (url.protocol !== "https:") throw new Error("Nicht unterstützte Zieladresse.");
      window.location.assign(url.href);
    },
    onError: () => {
      setConfirm(false);
      void status.refetch();
    },
  });
  const error = status.error || review.error || release.error;
  const data = status.data;
  const message = data ? messages[data.status] : null;
  const busy = review.isPending || release.isPending || status.isFetching;
  const cancel = () => {
    window.history.replaceState(null, "", window.location.pathname);
    setCancelled(true);
    client.removeQueries({ queryKey: key });
  };
  return (
    <div className="page">
      <header className="header">
        <BrandLogo className="logo" />
        <span>{branding?.short_name || branding?.name || "Linkschutz"}</span>
      </header>
      <main>
        <article className="card panel" aria-labelledby="page-title">
          <div
            className={"symbol " + (cancelled ? "cancelled" : data?.status || "review")}
            aria-hidden="true"
          >
            {cancelled ? "✓" : data?.status === "approved" ? "✓" : data?.status === "blocked" ? "×" : "!"}
          </div>
          <p className="eyebrow">E-Mail-Sicherheit</p>
          <h1 id="page-title">
            {cancelled
              ? "Aufruf abgebrochen"
              : !token
                ? "Linkschutz"
                : status.isPending
                  ? "Link wird geprüft"
                  : message?.title || "Link nicht verfügbar"}
          </h1>
          {cancelled ? (
            <p>Es wurde keine externe Webseite geöffnet. Sie können dieses Fenster schließen.</p>
          ) : !token ? (
            <p>
              Öffnen Sie einen von VAMIREO.linkprotect geschützten Link aus Ihrer E-Mail. Ohne gültigen Link
              bleibt der Aufruf gesperrt.
            </p>
          ) : (
            <>
              <div role="status" aria-live="polite">
                {message && <p>{message.description}</p>}
                {status.isPending && <p>Der Freigabestatus wird lokal abgerufen.</p>}
              </div>
              {review.data && (
                <p>
                  {review.data.notify
                    ? "Sie werden in VAMIREO.linkprotect benachrichtigt, sobald entschieden ist."
                    : "Ohne Anmeldung können wir Sie nicht benachrichtigen. Melden Sie sich an und fragen Sie erneut an, wenn Sie über die Entscheidung informiert werden möchten."}{" "}
                  <a href="/app/anfragen" target="_blank" rel="noopener noreferrer">
                    {review.data.notify ? "Meine Anfragen" : "Anmelden"} (neuer Tab)
                  </a>
                </p>
              )}
              {data && (
                <div className="target">
                  <span>Ziel-Domain</span>
                  <strong>{data.domain}</strong>
                  <div className="target-status">
                    <span>Freigabestatus</span>
                    <b className={data.status}>{message?.label}</b>
                  </div>
                </div>
              )}
              {error && (
                <p className="alert" role="alert">
                  {error instanceof Error ? error.message : "Ein Fehler ist aufgetreten."}
                </p>
              )}
              {data?.status === "approved" && (
                <label className="check">
                  <input type="checkbox" checked={confirm} onChange={(e) => setConfirm(e.target.checked)} />{" "}
                  Ich möchte die externe Seite öffnen und habe die Ziel-Domain überprüft.
                </label>
              )}
              <div className="actions">
                {data?.status === "review" && (
                  <button disabled={busy} onClick={() => review.mutate()}>
                    Prüfung bei der IT anfordern
                  </button>
                )}
                {data?.status === "approved" && (
                  <button disabled={busy || !confirm || !!error} onClick={() => release.mutate()}>
                    Externe Seite öffnen
                  </button>
                )}
                {(data?.status === "requested" || error) && (
                  <button
                    className="secondary"
                    disabled={busy}
                    onClick={() => {
                      review.reset();
                      release.reset();
                      void status.refetch();
                    }}
                  >
                    Status aktualisieren
                  </button>
                )}
                <button className="secondary" disabled={release.isPending} onClick={cancel}>
                  Aufruf abbrechen
                </button>
              </div>
            </>
          )}
          <aside>
            <strong>Hinweis:</strong> Geben Sie auf unbekannten Webseiten keine Passwörter oder vertraulichen
            Daten ein.
          </aside>
        </article>
      </main>
      <footer>VAMIREO.linkprotect {__APP_VERSION__} · Entwicklungsstand · nicht produktionsbereit</footer>
    </div>
  );
}
