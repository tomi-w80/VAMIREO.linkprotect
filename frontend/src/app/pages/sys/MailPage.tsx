import { useState, type FormEvent } from "react";
import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { Link, useSearchParams } from "react-router-dom";
import { api, query, type Page } from "../../client";
import { fmtTime } from "../../format";
import { useSession } from "../../session";
import {
  Check,
  Dialog,
  ErrorBox,
  Field,
  Outcome,
  PageHead,
  Pager,
  Success,
  Table,
  useAction,
} from "../../ui";

type Config = {
  enabled: boolean;
  host: string;
  port: number;
  security: "starttls" | "tls" | "none";
  username: string;
  from_address: string;
  from_name: string;
  reply_to: string;
  ca_certificates_pem: string;
  max_attempts: number;
  revision: number;
  has_password: boolean;
};
type Template = {
  key: string;
  label: string;
  subject: string;
  body: string;
  custom: boolean;
  placeholders: { name: string; description: string; required: boolean }[];
};
type Message = {
  id: string;
  recipient: string;
  template: string;
  status: string;
  attempts: number;
  max_attempts: number;
  last_error: string | null;
  created_at: string;
  sent_at: string | null;
  next_attempt_at: string | null;
};
const PORTS = { starttls: 587, tls: 465, none: 25 };
const STATES: Record<string, string> = {
  pending: "Wartet",
  sending: "Wird gesendet",
  sent: "Gesendet",
  failed: "Fehlgeschlagen",
};

export default function MailPage() {
  const { can } = useSession();
  const [params] = useSearchParams();
  const view = params.get("bereich") ?? (params.has("status") ? "protokoll" : "server");
  const tab = (key: string, label: string) => (
    <Link to={{ search: "?bereich=" + key }} aria-current={view === key ? "page" : undefined}>
      {label}
    </Link>
  );
  return (
    <>
      <PageHead
        title="E-Mail-Versand"
        intro="Benachrichtigungen werden über Ihren eigenen Mailserver verschickt. E-Mails enthalten nie die Adresse eines geschützten Links."
      />
      <nav className="tabs" aria-label="Bereiche des E-Mail-Versands">
        {tab("server", "Mailserver")}
        {tab("vorlagen", "Vorlagen")}
        {can("sys.mail.log") && tab("protokoll", "Versandprotokoll")}
      </nav>
      {view === "vorlagen" ? (
        <Templates />
      ) : view === "protokoll" && can("sys.mail.log") ? (
        <Log initial={params.get("status") ?? ""} />
      ) : (
        <Server />
      )}
    </>
  );
}

function Server() {
  const { data, error } = useQuery({ queryKey: ["mail"], queryFn: () => api.get<Config>("/api/sys/mail") });
  return (
    <>
      <ErrorBox error={error} />
      {data && <ServerForm data={data} />}
    </>
  );
}

function ServerForm({ data }: { data: Config }) {
  const { can, user } = useSession();
  const write = can("sys.mail.write");
  const [form, setForm] = useState(data);
  const [password, setPassword] = useState("");
  const relay = form.security === "none";
  const [confirmed, setConfirmed] = useState(relay);
  const [recipient, setRecipient] = useState(user.email);
  const payload = () => {
    const { has_password: _, ...body } = form;
    if (relay) return { ...body, username: "", password: "", confirm_unencrypted: confirmed };
    return { ...body, password: password || (form.username ? null : "") };
  };
  const save = useAction(
    () => api.put<Config>("/api/sys/mail", payload()),
    ["mail"],
    (saved) => {
      setForm(saved);
      setPassword("");
    },
  );
  const test = useAction(() => api.post("/api/sys/mail/test", { recipient, config: payload() }));
  const text = (
    key: "host" | "username" | "from_address" | "from_name" | "reply_to",
    label: string,
    type = "text",
    hint?: string,
  ) => (
    <Field label={label} hint={hint}>
      {(ids) => (
        <input
          {...ids}
          type={type}
          autoComplete="off"
          maxLength={key === "from_name" ? 120 : 254}
          value={form[key]}
          onChange={(e) => setForm({ ...form, [key]: e.target.value })}
        />
      )}
    </Field>
  );
  return (
    <div className="grid-2">
      <section className="card">
        <h2>Mailserver</h2>
        <form
          className="form"
          onSubmit={(e) => {
            e.preventDefault();
            save.mutate();
          }}
        >
          <fieldset className="plain form" disabled={!write}>
            <Check
              label="E-Mail-Versand aktivieren"
              checked={form.enabled}
              onChange={(e) => setForm({ ...form, enabled: e.target.checked })}
            />
            {text("host", "Server (DNS-Name)")}
            <Field
              label="Verschlüsselung"
              hint={
                relay
                  ? "E-Mails laufen im Klartext durch Ihr Netz. Eine Anmeldung ist so nicht möglich."
                  : "Das Zertifikat des Mailservers wird immer geprüft."
              }
            >
              {(ids) => (
                <select
                  {...ids}
                  value={form.security}
                  onChange={(e) => {
                    const security = e.target.value as Config["security"];
                    setForm({ ...form, security, port: PORTS[security] });
                  }}
                >
                  <option value="starttls">STARTTLS (empfohlen, Port 587)</option>
                  <option value="tls">TLS (Port 465)</option>
                  <option value="none">Unverschlüsselt, nur internes Relay (Port 25)</option>
                </select>
              )}
            </Field>
            {relay && (
              <Check
                label="Der Mailserver ist nur im internen Netz erreichbar, unverschlüsselte Übertragung ist zulässig."
                required
                checked={confirmed}
                onChange={(e) => setConfirmed(e.target.checked)}
              />
            )}
            <Field label="Port">
              {(ids) => (
                <input
                  {...ids}
                  type="number"
                  required
                  min={1}
                  max={65535}
                  value={Number.isNaN(form.port) ? "" : form.port}
                  onChange={(e) => setForm({ ...form, port: e.target.valueAsNumber })}
                />
              )}
            </Field>
            {!relay && (
              <>
                {text("username", "Benutzername (optional)")}
                <Field
                  label="Passwort"
                  hint={data.has_password ? "Gespeichert. Leer lassen, um es beizubehalten." : undefined}
                >
                  {(ids) => (
                    <input
                      {...ids}
                      type="password"
                      autoComplete="new-password"
                      maxLength={1024}
                      value={password}
                      onChange={(e) => setPassword(e.target.value)}
                    />
                  )}
                </Field>
              </>
            )}
            {text("from_address", "Absenderadresse", "email")}
            {text("from_name", "Absendername")}
            {text("reply_to", "Antwortadresse (optional)", "email")}
            <Field label="Sendeversuche" hint="Danach gilt eine E-Mail als fehlgeschlagen.">
              {(ids) => (
                <input
                  {...ids}
                  type="number"
                  required
                  min={1}
                  max={10}
                  value={Number.isNaN(form.max_attempts) ? "" : form.max_attempts}
                  onChange={(e) => setForm({ ...form, max_attempts: e.target.valueAsNumber })}
                />
              )}
            </Field>
            {!relay && (
              <Field label="Eigene CA-Zertifikate (PEM, optional)">
                {(ids) => (
                  <textarea
                    {...ids}
                    rows={4}
                    maxLength={65536}
                    value={form.ca_certificates_pem}
                    onChange={(e) => setForm({ ...form, ca_certificates_pem: e.target.value })}
                  />
                )}
              </Field>
            )}
          </fieldset>
          <Outcome action={save}>E-Mail-Versand gespeichert.</Outcome>
          {write && <button disabled={save.isPending}>Speichern</button>}
        </form>
      </section>
      {write && (
        <section className="card">
          <h2>Testnachricht</h2>
          <form
            className="form"
            onSubmit={(e) => {
              e.preventDefault();
              test.mutate();
            }}
          >
            <p className="muted">Verwendet die Angaben links, auch wenn sie noch nicht gespeichert sind.</p>
            <Field label="Empfänger">
              {(ids) => (
                <input
                  {...ids}
                  type="email"
                  required
                  maxLength={254}
                  value={recipient}
                  onChange={(e) => setRecipient(e.target.value)}
                />
              )}
            </Field>
            <Outcome action={test}>Der Mailserver hat die Testnachricht angenommen.</Outcome>
            <button className="secondary" disabled={test.isPending}>
              {test.isPending ? "Wird gesendet…" : "Testnachricht senden"}
            </button>
          </form>
        </section>
      )}
    </div>
  );
}

function Templates() {
  const { data, error } = useQuery({
    queryKey: ["mail-templates"],
    queryFn: () => api.get<Template[]>("/api/sys/mail/templates"),
  });
  return (
    <>
      <ErrorBox error={error} />
      {data?.map((t) => (
        <TemplateForm key={t.key} template={t} />
      ))}
    </>
  );
}

function TemplateForm({ template }: { template: Template }) {
  const write = useSession().can("sys.mail.write");
  const [form, setForm] = useState({ subject: template.subject, body: template.body });
  const path = "/api/sys/mail/templates/" + template.key;
  const save = useAction(() => api.put(path, form), ["mail-templates"]);
  const reset = useAction(
    () => api.delete<Template>(path),
    ["mail-templates"],
    ({ subject, body }) => {
      setForm({ subject, body });
      save.reset();
    },
  );
  const preview = useAction(() => api.post<{ subject: string; body: string }>(path + "/preview", form));
  return (
    <details className="card">
      <summary>
        <h2>{template.label}</h2>
        <span className="muted">{template.custom ? "angepasst" : "Standard"}</span>
      </summary>
      <form
        className="form"
        onSubmit={(e) => {
          e.preventDefault();
          save.mutate();
        }}
      >
        <Field label="Betreff">
          {(ids) => (
            <input
              {...ids}
              required
              maxLength={200}
              readOnly={!write}
              value={form.subject}
              onChange={(e) => setForm({ ...form, subject: e.target.value })}
            />
          )}
        </Field>
        <Field label="Text">
          {(ids) => (
            <textarea
              {...ids}
              required
              rows={12}
              maxLength={5000}
              readOnly={!write}
              value={form.body}
              onChange={(e) => setForm({ ...form, body: e.target.value })}
            />
          )}
        </Field>
        <div>
          <h3>Platzhalter</h3>
          <ul>
            {template.placeholders.map((p) => (
              <li key={p.name}>
                <code>{`{{${p.name}}}`}</code> {p.description}
                {p.required && " (Pflicht)"}
              </li>
            ))}
          </ul>
        </div>
        <ErrorBox error={reset.error ?? preview.error} />
        <Outcome action={save}>Vorlage gespeichert.</Outcome>
        <div className="button-row">
          {write && <button disabled={save.isPending}>Speichern</button>}
          <button
            type="button"
            className="secondary"
            disabled={preview.isPending}
            onClick={() => preview.mutate()}
          >
            Vorschau
          </button>
          {write && template.custom && (
            <button
              type="button"
              className="secondary"
              disabled={reset.isPending}
              onClick={() => reset.mutate()}
            >
              Auf Standard zurücksetzen
            </button>
          )}
        </div>
      </form>
      {preview.data && (
        <Dialog title="Vorschau mit Beispielwerten" onClose={() => preview.reset()}>
          <p>
            <strong>{preview.data.subject}</strong>
          </p>
          <pre>{preview.data.body}</pre>
        </Dialog>
      )}
    </details>
  );
}

function Log({ initial }: { initial: string }) {
  const { can } = useSession();
  const [filter, setFilter] = useState({ status: initial, recipient: "", page: 1 });
  const { data, error } = useQuery({
    queryKey: ["mail-log", filter],
    queryFn: () => api.get<Page<Message>>("/api/sys/mail/log" + query(filter)),
    placeholderData: keepPreviousData,
  });
  const resend = useAction((id: string) => api.post(`/api/sys/mail/log/${id}/resend`), ["mail-log"]);
  const content = useAction((id: string) =>
    api.get<{ subject: string; body: string }>(`/api/sys/mail/log/${id}/content`),
  );
  return (
    <>
      <form
        className="filters"
        onSubmit={(e: FormEvent<HTMLFormElement>) => {
          e.preventDefault();
          setFilter({
            ...filter,
            page: 1,
            recipient: String(new FormData(e.currentTarget).get("recipient")).trim(),
          });
        }}
      >
        <Field label="Status">
          {(ids) => (
            <select
              {...ids}
              value={filter.status}
              onChange={(e) => setFilter({ ...filter, page: 1, status: e.target.value })}
            >
              <option value="">Alle</option>
              {Object.entries(STATES).map(([k, v]) => (
                <option key={k} value={k}>
                  {v}
                </option>
              ))}
            </select>
          )}
        </Field>
        <Field label="Empfänger enthält">
          {(ids) => <input {...ids} name="recipient" type="search" maxLength={254} />}
        </Field>
        <button className="secondary">Filtern</button>
      </form>
      <ErrorBox error={error ?? resend.error ?? content.error} />
      {resend.isSuccess && <Success>Die E-Mail wird erneut gesendet.</Success>}
      {data && (
        <section className="card">
          {data.items.length ? (
            <Table label="Versandprotokoll" head={["Erstellt", "Empfänger", "Anlass", "Status", "Aktion"]}>
              {data.items.map((m) => (
                <tr key={m.id}>
                  <td className="nowrap">{fmtTime(m.created_at)}</td>
                  <td className="wrap">{m.recipient}</td>
                  <td>{m.template}</td>
                  <td>
                    {STATES[m.status] ?? m.status}
                    <small>
                      {m.status === "sent"
                        ? fmtTime(m.sent_at)
                        : `Versuch ${m.attempts} von ${m.max_attempts}` +
                          (m.status === "pending" && m.attempts
                            ? `, nächster ${fmtTime(m.next_attempt_at)}`
                            : "")}
                    </small>
                    {m.status !== "sent" && m.last_error && <small>{m.last_error}</small>}
                  </td>
                  <td>
                    <div className="button-row">
                      {m.status === "failed" && (
                        <button
                          className="secondary"
                          disabled={resend.isPending}
                          onClick={() => resend.mutate(m.id)}
                        >
                          Erneut senden
                        </button>
                      )}
                      {can("sys.mail.content") && (
                        <button
                          className="secondary"
                          disabled={content.isPending}
                          onClick={() => content.mutate(m.id)}
                        >
                          Inhalt
                        </button>
                      )}
                    </div>
                  </td>
                </tr>
              ))}
            </Table>
          ) : (
            <p>Keine E-Mails für diese Auswahl.</p>
          )}
          <Pager data={data} onPage={(page) => setFilter({ ...filter, page })} />
        </section>
      )}
      {content.data && (
        <Dialog title="E-Mail-Inhalt" onClose={() => content.reset()}>
          <p>
            <strong>{content.data.subject}</strong>
          </p>
          <pre>{content.data.body}</pre>
        </Dialog>
      )}
    </>
  );
}
