export type LinkStatus = {
  domain: string;
  status: "review" | "requested" | "approved" | "blocked";
  notify?: boolean;
};
export function getToken(hash: string): string | null {
  const token = new URLSearchParams(hash.slice(1)).get("token");
  return token && /^[0-9a-f]{48}\.[0-9a-f]{64}$/.test(token) ? token : null;
}
export async function post<T>(action: "status" | "review" | "release", token: string): Promise<T> {
  const res = await fetch("/api/link/" + action, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ token }),
    cache: "no-store",
    credentials: "same-origin",
    referrerPolicy: "no-referrer",
  });
  if (!res.ok) {
    if (res.status === 404) throw new Error("Dieser Link ist ungültig oder abgelaufen.");
    if (res.status === 403) throw new Error("Der Link ist nicht (mehr) freigegeben.");
    throw new Error("Der Linkschutz ist derzeit nicht erreichbar. Bitte versuchen Sie es später erneut.");
  }
  return res.json() as Promise<T>;
}
export const messages: Record<LinkStatus["status"], { title: string; description: string; label: string }> = {
  review: {
    title: "Externer Link angehalten",
    description:
      "Der Link ist noch nicht freigegeben. Ihre IT-Abteilung kann ihn prüfen, wenn Sie den Aufruf benötigen.",
    label: "Prüfung erforderlich",
  },
  requested: {
    title: "Prüfung angefordert",
    description:
      "Ihre Anfrage ist eingegangen. Rufen Sie diese Seite später erneut auf, um den Freigabestatus zu prüfen.",
    label: "Freigabe ausstehend",
  },
  approved: {
    title: "Link zur Freigabe verfügbar",
    description:
      "Diese Adresse wurde zur Nutzung freigegeben. Eine Freigabe ist keine Garantie für sichere Inhalte. Prüfen Sie die Zieladresse und öffnen Sie sie nur, wenn Sie ihr vertrauen.",
    label: "Freigegeben",
  },
  blocked: {
    title: "Link gesperrt",
    description: "Der Link darf nicht geöffnet werden. Wenden Sie sich bei Rückfragen an Ihre IT-Abteilung.",
    label: "Gesperrt",
  },
};
