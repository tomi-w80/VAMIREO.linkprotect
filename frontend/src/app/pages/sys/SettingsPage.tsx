import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { api } from "../../client";
import { useSession } from "../../session";
import { Check, ErrorBox, Field, Outcome, PageHead, useAction } from "../../ui";

type App = { name: string; url: string };
type Numbers = {
  session_idle_minutes: number;
  session_absolute_hours: number;
  link_ttl_days: number;
  approval_default_days: number;
  approval_max_days: number;
  notification_retention_days: number;
  mail_log_retention_days: number;
  audit_retention_months: number;
};
type Settings = Numbers & {
  release_mail_enabled: boolean;
  review_mail_to: "reviewers" | "shared" | "both";
  review_mail_address: string;
  helpdesk: string;
  vamireo_apps: App[];
  revision: number;
  public_url: string;
};
const GROUPS: [string, string, [keyof Numbers, string, number, number][]][] = [
  [
    "Links und Freigaben",
    "Nach dieser Frist lässt sich ein geschützter Link nicht mehr öffnen. Die gespeicherte Zieladresse wird gelöscht.",
    [
      ["link_ttl_days", "Links verfügbar für (Tage)", 1, 365],
      ["approval_default_days", "Vorgabe für Freigaben (Tage)", 1, 365],
      ["approval_max_days", "Höchstdauer für Freigaben (Tage)", 1, 365],
    ],
  ],
  [
    "Sitzungen",
    "",
    [
      ["session_idle_minutes", "Abmelden ohne Aktivität nach (Minuten)", 5, 240],
      ["session_absolute_hours", "Abmelden spätestens nach (Stunden)", 1, 24],
    ],
  ],
  [
    "Löschfristen",
    "Ältere Einträge werden stündlich gelöscht.",
    [
      ["notification_retention_days", "Benachrichtigungen (Tage)", 1, 730],
      ["mail_log_retention_days", "Versandprotokoll (Tage)", 7, 730],
      ["audit_retention_months", "Protokolle (Monate)", 3, 120],
    ],
  ],
];

export default function SettingsPage() {
  const { data, error } = useQuery({
    queryKey: ["settings"],
    queryFn: () => api.get<Settings>("/api/sys/settings"),
  });
  return (
    <>
      <PageHead title="Einstellungen" intro="Allgemeine Vorgaben für alle Benutzer." />
      <ErrorBox error={error} />
      {data && <Form data={data} />}
    </>
  );
}

function Form({ data }: { data: Settings }) {
  const write = useSession().can("sys.settings.write");
  const [form, setForm] = useState(data);
  const save = useAction(
    () => {
      const { public_url: _, ...body } = form;
      return api.put<Settings>("/api/sys/settings", body);
    },
    ["settings", "apps"],
    setForm,
  );
  const apps = form.vamireo_apps;
  const setApps = (vamireo_apps: App[]) => setForm({ ...form, vamireo_apps });
  const change = (i: number, values: Partial<App>) =>
    setApps(apps.map((a, x) => (x === i ? { ...a, ...values } : a)));
  const moveUp = (i: number) => {
    const next = [...apps];
    [next[i - 1], next[i]] = [next[i]!, next[i - 1]!];
    setApps(next);
  };
  return (
    <form
      onSubmit={(e) => {
        e.preventDefault();
        save.mutate();
      }}
    >
      <fieldset className="plain" disabled={!write}>
        <div className="grid-2">
          {GROUPS.map(([title, hint, fields]) => (
            <section className="card form" key={title}>
              <h2>{title}</h2>
              {hint && <p className="muted">{hint}</p>}
              {fields.map(([key, label, min, max]) => (
                <Field key={key} label={label} hint={`${min} bis ${max}`}>
                  {(ids) => (
                    <input
                      {...ids}
                      type="number"
                      required
                      min={min}
                      max={max}
                      value={Number.isNaN(form[key]) ? "" : form[key]}
                      onChange={(e) => setForm({ ...form, [key]: e.target.valueAsNumber })}
                    />
                  )}
                </Field>
              ))}
            </section>
          ))}
          <section className="card form">
            <h2>E-Mails zu Freigabeanfragen</h2>
            <Field
              label="Neue Anfragen melden an"
              hint="In der Anwendung sehen alle Linkprüfer neue Anfragen immer über die Glocke."
            >
              {(ids) => (
                <select
                  {...ids}
                  value={form.review_mail_to}
                  onChange={(e) =>
                    setForm({ ...form, review_mail_to: e.target.value as Settings["review_mail_to"] })
                  }
                >
                  <option value="reviewers">Alle Linkprüfer persönlich</option>
                  <option value="shared">Nur eine gemeinsame Adresse</option>
                  <option value="both">Gemeinsame Adresse und alle Linkprüfer</option>
                </select>
              )}
            </Field>
            {form.review_mail_to !== "reviewers" && (
              <Field label="Gemeinsame E-Mail-Adresse" hint="Zum Beispiel die Adresse Ihres Ticketsystems.">
                {(ids) => (
                  <input
                    {...ids}
                    type="email"
                    required
                    maxLength={254}
                    value={form.review_mail_address}
                    onChange={(e) => setForm({ ...form, review_mail_address: e.target.value })}
                  />
                )}
              </Field>
            )}
          </section>
          <section className="card form">
            <h2>Allgemein</h2>
            <Field label="Adresse der Anwendung" hint="Wird auf dem Server in der Datei .env festgelegt.">
              {(ids) => <input {...ids} readOnly value={data.public_url} />}
            </Field>
            <Field
              label="Hilfe und Kontakt"
              hint="Erscheint unter Software-Info, z. B. Telefonnummer des Helpdesks."
            >
              {(ids) => (
                <input
                  {...ids}
                  maxLength={200}
                  value={form.helpdesk}
                  onChange={(e) => setForm({ ...form, helpdesk: e.target.value })}
                />
              )}
            </Field>
            <Check
              label="Update-Mitteilungen per E-Mail versenden"
              hint="Nach einem Update erhalten alle aktiven Konten mit E-Mail-Adresse die Neuerungen."
              checked={form.release_mail_enabled}
              onChange={(e) => setForm({ ...form, release_mail_enabled: e.target.checked })}
            />
          </section>
        </div>
        <section className="card form">
          <h2>VAMIREO-Anwendungen</h2>
          <p className="muted">
            Diese Links erscheinen unten in der Navigation. Einträge ohne Adresse werden nicht gespeichert.
          </p>
          {apps.map((a, i) => (
            <div className="app-row" key={i}>
              <Field label="Name">
                {(ids) => (
                  <input
                    {...ids}
                    required
                    maxLength={60}
                    placeholder="VAMIREO.doku"
                    value={a.name}
                    onChange={(e) => change(i, { name: e.target.value })}
                  />
                )}
              </Field>
              <Field label="Adresse">
                {(ids) => (
                  <input
                    {...ids}
                    type="url"
                    maxLength={300}
                    placeholder="https://"
                    value={a.url}
                    onChange={(e) => change(i, { url: e.target.value })}
                  />
                )}
              </Field>
              <button type="button" className="secondary" disabled={i === 0} onClick={() => moveUp(i)}>
                Nach oben<span className="sr-only">{a.name}</span>
              </button>
              <button
                type="button"
                className="secondary"
                onClick={() => setApps(apps.filter((_, x) => x !== i))}
              >
                Entfernen<span className="sr-only">{a.name}</span>
              </button>
            </div>
          ))}
          <button
            type="button"
            className="secondary"
            disabled={apps.length >= 20}
            onClick={() => setApps([...apps, { name: "", url: "" }])}
          >
            Anwendung hinzufügen
          </button>
        </section>
      </fieldset>
      <Outcome action={save}>Einstellungen gespeichert.</Outcome>
      {write && <button disabled={save.isPending}>Einstellungen speichern</button>}
    </form>
  );
}
