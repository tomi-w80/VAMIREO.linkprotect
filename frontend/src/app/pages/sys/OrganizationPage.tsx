import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { BrandLogo } from "../../../shared/branding";
import { api } from "../../client";
import { useSession } from "../../session";
import { ErrorBox, Field, Outcome, PageHead, useAction } from "../../ui";

type Org = {
  name: string;
  short_name: string;
  address: string;
  phone: string;
  email: string;
  website: string;
  has_logo: boolean;
};
const FIELDS: [keyof Omit<Org, "has_logo">, string, string, number][] = [
  ["name", "Name der Organisation", "text", 200],
  ["short_name", "Kurzname", "text", 80],
  ["address", "Anschrift", "text", 300],
  ["phone", "Telefon", "tel", 64],
  ["email", "E-Mail", "email", 200],
  ["website", "Website", "url", 300],
];

export default function OrganizationPage() {
  const { data, error } = useQuery({
    queryKey: ["organization"],
    queryFn: () => api.get<Org>("/api/sys/organization"),
  });
  return (
    <>
      <PageHead
        title="Organisation"
        intro="Stammdaten und Logo erscheinen in der Anwendung und im Linkschutz-Portal."
      />
      <ErrorBox error={error} />
      {data && (
        <div className="grid-2">
          <MasterData data={data} />
          <Logo hasLogo={data.has_logo} />
        </div>
      )}
    </>
  );
}

function MasterData({ data }: { data: Org }) {
  const write = useSession().can("sys.organization.write");
  const [form, setForm] = useState(data);
  const save = useAction(() => {
    const { has_logo: _, ...body } = form;
    return api.put("/api/sys/organization", body);
  }, ["organization", "branding"]);
  return (
    <section className="card">
      <h2>Stammdaten</h2>
      <form
        className="form"
        onSubmit={(e) => {
          e.preventDefault();
          save.mutate();
        }}
      >
        {FIELDS.map(([key, label, type, max]) => (
          <Field key={key} label={label}>
            {(ids) => (
              <input
                {...ids}
                type={type}
                maxLength={max}
                readOnly={!write}
                value={form[key]}
                onChange={(e) => setForm({ ...form, [key]: e.target.value })}
              />
            )}
          </Field>
        ))}
        <Outcome action={save}>Stammdaten gespeichert.</Outcome>
        {write && <button disabled={save.isPending}>Speichern</button>}
      </form>
    </section>
  );
}

const MAX_LOGO = 1024 * 1024;

function Logo({ hasLogo }: { hasLogo: boolean }) {
  const write = useSession().can("sys.organization.write");
  const [picked, setPicked] = useState<{ file: File; url: string } | null>(null);
  const [tooLarge, setTooLarge] = useState(false);
  const pick = (file: File | null) => {
    if (picked) URL.revokeObjectURL(picked.url);
    setPicked(file && { file, url: URL.createObjectURL(file) });
  };
  const save = useAction(
    (next: File | null) =>
      next ? api.put("/api/sys/organization/logo", next) : api.delete("/api/sys/organization/logo"),
    ["organization", "branding"],
    () => pick(null),
  );
  return (
    <section className="card">
      <h2>Organisationslogo</h2>
      <div className="logo-preview">
        {picked ? <img src={picked.url} alt="Vorschau des ausgewählten Logos" /> : <BrandLogo />}
      </div>
      {write && (
        <div className="form">
          <Field
            label="Datei auswählen"
            hint="PNG, JPEG oder WebP, höchstens 1 MB. Die Datei wird auf Schadsoftware geprüft."
          >
            {(ids) => (
              <input
                {...ids}
                type="file"
                accept="image/png,image/jpeg,image/webp"
                onChange={(e) => {
                  const next = e.target.files?.[0] ?? null;
                  setTooLarge(!!next && next.size > MAX_LOGO);
                  pick(next && next.size <= MAX_LOGO ? next : null);
                }}
              />
            )}
          </Field>
          {tooLarge && <ErrorBox error={new Error("Das Logo ist größer als 1 MB.")} />}
          <Outcome action={save}>Logo aktualisiert.</Outcome>
          <div className="button-row">
            <button disabled={save.isPending || !picked} onClick={() => picked && save.mutate(picked.file)}>
              Logo übernehmen
            </button>
            <button
              className="secondary"
              disabled={save.isPending || !hasLogo}
              onClick={() => save.mutate(null)}
            >
              Auf Produktlogo zurücksetzen
            </button>
          </div>
        </div>
      )}
    </section>
  );
}
