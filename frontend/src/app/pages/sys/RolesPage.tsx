import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { api } from "../../client";
import { useSession } from "../../session";
import { Check, Dialog, ErrorBox, Field, PageHead, Success, useAction } from "../../ui";

type Area = "sys" | "work";
type Role = {
  id: string;
  name: string;
  description: string;
  area: Area;
  builtin: boolean;
  editable: boolean;
  permissions: string[];
  revision: number;
  users: number;
};
type Permission = { id: string; area: Area; group: string; label: string };
const AREAS: Record<Area, string> = { sys: "Sys-Bereich", work: "Fachbereich" };

export default function RolesPage() {
  const { can } = useSession();
  const [open, setOpen] = useState<{ kind: "edit"; role?: Role } | { kind: "delete"; role: Role } | null>(
    null,
  );
  const [done, setDone] = useState("");
  const { data, error } = useQuery({
    queryKey: ["roles"],
    queryFn: () => api.get<{ roles: Role[]; catalogue: Permission[] }>("/api/sys/roles"),
  });
  const finish = (text: string) => {
    setOpen(null);
    setDone(text);
  };
  const remove = useAction(
    (role: Role) => api.delete("/api/sys/roles/" + role.id),
    ["roles"],
    (_, role) => finish(`Rolle „${role.name}“ gelöscht.`),
  );
  const label = (id: string) => data?.catalogue.find((p) => p.id === id)?.label ?? id;
  return (
    <>
      <PageHead
        title="Rollen und Rechte"
        intro="Jedes Konto hat genau eine Rolle. Eine Rolle gehört entweder zum Sys-Bereich oder zum Fachbereich; beides zugleich ist nicht möglich. Rechte gelten für die gesamte Anwendung."
      >
        {can("sys.roles.write") && (
          <button
            onClick={() => {
              setDone("");
              setOpen({ kind: "edit" });
            }}
          >
            Rolle anlegen
          </button>
        )}
      </PageHead>
      <ErrorBox error={error} />
      {done && <Success>{done}</Success>}
      <div className="grid-3">
        {data?.roles.map((r) => (
          <section className="card" key={r.id}>
            <h2>{r.name}</h2>
            <p className="muted">
              {r.id === "none" ? "Ohne Bereich" : AREAS[r.area]} · {r.users}{" "}
              {r.users === 1 ? "Konto" : "Konten"}
              {r.builtin && " · mitgeliefert"}
            </p>
            {r.description && <p>{r.description}</p>}
            {r.permissions.length ? (
              <ul>
                {r.permissions.map((p) => (
                  <li key={p}>{label(p)}</li>
                ))}
              </ul>
            ) : (
              <p>Keine Rechte.</p>
            )}
            {can("sys.roles.write") && r.editable && (
              <div className="button-row">
                <button className="secondary" onClick={() => setOpen({ kind: "edit", role: r })}>
                  Bearbeiten<span className="sr-only">{r.name}</span>
                </button>
                {!r.builtin && (
                  <button className="secondary" onClick={() => setOpen({ kind: "delete", role: r })}>
                    Löschen<span className="sr-only">{r.name}</span>
                  </button>
                )}
              </div>
            )}
          </section>
        ))}
      </div>
      {open?.kind === "edit" && data && (
        <RoleForm role={open.role} catalogue={data.catalogue} onClose={() => setOpen(null)} onDone={finish} />
      )}
      {open?.kind === "delete" && (
        <Dialog title="Rolle löschen" onClose={() => setOpen(null)}>
          <p>
            Die Rolle <strong>{open.role.name}</strong> wird gelöscht. Das geht nur, wenn sie keinem Konto
            zugewiesen ist.
          </p>
          <ErrorBox error={remove.error} />
          <button className="danger" disabled={remove.isPending} onClick={() => remove.mutate(open.role)}>
            Rolle löschen
          </button>
        </Dialog>
      )}
    </>
  );
}

function RoleForm({
  role,
  catalogue,
  onClose,
  onDone,
}: {
  role?: Role;
  catalogue: Permission[];
  onClose: () => void;
  onDone: (text: string) => void;
}) {
  const { can } = useSession();
  const [form, setForm] = useState({
    name: role?.name ?? "",
    description: role?.description ?? "",
    area: role?.area ?? ("work" as Area),
    permissions: role?.permissions ?? [],
  });
  const save = useAction(
    () =>
      role
        ? api.put("/api/sys/roles/" + role.id, { ...form, revision: role.revision })
        : api.post("/api/sys/roles", form),
    ["roles"],
    () => onDone(`Rolle „${form.name}“ gespeichert.`),
  );
  const offered = catalogue.filter((p) => p.area === form.area);
  return (
    <Dialog title={role ? "Rolle bearbeiten" : "Rolle anlegen"} onClose={onClose}>
      <form
        className="form"
        onSubmit={(e) => {
          e.preventDefault();
          save.mutate();
        }}
      >
        <Field label="Name">
          {(ids) => (
            <input
              {...ids}
              required
              maxLength={80}
              value={form.name}
              onChange={(e) => setForm({ ...form, name: e.target.value })}
            />
          )}
        </Field>
        <Field label="Beschreibung (optional)">
          {(ids) => (
            <input
              {...ids}
              maxLength={300}
              value={form.description}
              onChange={(e) => setForm({ ...form, description: e.target.value })}
            />
          )}
        </Field>
        <Field label="Bereich" hint={role ? "Der Bereich einer Rolle steht fest." : undefined}>
          {(ids) => (
            <select
              {...ids}
              disabled={!!role}
              value={form.area}
              onChange={(e) => setForm({ ...form, area: e.target.value as Area, permissions: [] })}
            >
              <option value="work">{AREAS.work}</option>
              <option value="sys">{AREAS.sys}</option>
            </select>
          )}
        </Field>
        {[...new Set(offered.map((p) => p.group))].map((group) => (
          <fieldset key={group}>
            <legend>{group}</legend>
            {offered
              .filter((p) => p.group === group)
              .map((p) => (
                <Check
                  key={p.id}
                  label={p.label}
                  checked={form.permissions.includes(p.id)}
                  disabled={p.area === "sys" && !can(p.id)}
                  onChange={(e) =>
                    setForm({
                      ...form,
                      permissions: e.target.checked
                        ? [...form.permissions, p.id]
                        : form.permissions.filter((x) => x !== p.id),
                    })
                  }
                />
              ))}
          </fieldset>
        ))}
        <ErrorBox error={save.error} />
        <button disabled={save.isPending}>Speichern</button>
      </form>
    </Dialog>
  );
}
