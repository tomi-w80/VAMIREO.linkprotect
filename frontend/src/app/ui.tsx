import { Link, useLocation } from "react-router-dom";
import { HELP } from "./help";
import { useEffect, useId, useRef, type ReactNode } from "react";
import { useMutation, useQueryClient, type UseMutationResult } from "@tanstack/react-query";
import { errorText, type User } from "./client";
import { STATUS_NAMES } from "./format";

export function ErrorBox({ error }: { error: unknown }) {
  return error ? (
    <p className="alert" role="alert">
      {errorText(error)}
    </p>
  ) : null;
}

export function Success({ children }: { children: ReactNode }) {
  return (
    <p className="success" role="status">
      {children}
    </p>
  );
}

/** Änderung ausführen und danach die betroffenen Abfragen neu laden. */
export function useAction<V = void, R = unknown>(
  run: (value: V) => Promise<R>,
  refresh: string[] = [],
  done?: (result: R, value: V) => void,
): UseMutationResult<R, Error, V> {
  const client = useQueryClient();
  return useMutation({
    mutationFn: run,
    onSuccess: async (result, value) => {
      done?.(result, value);
      await Promise.all(refresh.map((key) => client.invalidateQueries({ queryKey: [key] })));
    },
  });
}

export function Outcome({
  action,
  children,
}: {
  action: { error: unknown; isSuccess: boolean };
  children: ReactNode;
}) {
  return (
    <>
      <ErrorBox error={action.error} />
      {action.isSuccess && <Success>{children}</Success>}
    </>
  );
}

export function PageHead({
  title,
  intro,
  children,
}: {
  title: string;
  intro?: ReactNode;
  children?: ReactNode;
}) {
  useEffect(() => {
    document.title = `${title} | VAMIREO.linkprotect`;
  }, [title]);
  const help = HELP[useLocation().pathname];
  return (
    <div className="page-head">
      <div>
        <div className="page-title">
          <h1>{title}</h1>
          {help && (
            <Link className="help-link no-print" to={help} aria-label={`Hilfe zu ${title}`} title="Hilfe">
              ?
            </Link>
          )}
        </div>
        {intro && <p className="muted">{intro}</p>}
      </div>
      {children && <div className="button-row no-print">{children}</div>}
    </div>
  );
}

export function Check({
  label,
  hint,
  ...input
}: { label: ReactNode; hint?: ReactNode } & React.InputHTMLAttributes<HTMLInputElement>) {
  return (
    <label className="check">
      <input type="checkbox" {...input} />
      <span>
        {label}
        {hint && <small>{hint}</small>}
      </span>
    </label>
  );
}

export function Field({
  label,
  hint,
  children,
}: {
  label: string;
  hint?: ReactNode;
  children: (ids: { id: string; "aria-describedby"?: string }) => ReactNode;
}) {
  const id = useId();
  return (
    <div className="field">
      <label htmlFor={id}>{label}</label>
      {children({ id, "aria-describedby": hint ? id + "-h" : undefined })}
      {hint && (
        <small id={id + "-h"} className="muted">
          {hint}
        </small>
      )}
    </div>
  );
}

/** Breite Tabellen scrollen in ihrem Rahmen und bleiben dabei per Tastatur erreichbar. */
export function Table({ label, head, children }: { label: string; head: string[]; children: ReactNode }) {
  return (
    <div className="table-wrap" role="region" aria-label={label} tabIndex={0}>
      <table>
        <thead>
          <tr>
            {head.map((h) => (
              <th key={h} scope="col">
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>{children}</tbody>
      </table>
    </div>
  );
}

export function Pager({
  data,
  onPage,
}: {
  data: { total: number; page: number; page_size: number };
  onPage: (page: number) => void;
}) {
  const pages = Math.max(1, Math.ceil(data.total / data.page_size));
  if (pages === 1) return null;
  return (
    <nav className="pager" aria-label="Seiten">
      <button className="secondary" disabled={data.page <= 1} onClick={() => onPage(data.page - 1)}>
        Zurück
      </button>
      <span>
        Seite {data.page} von {pages}
      </span>
      <button className="secondary" disabled={data.page >= pages} onClick={() => onPage(data.page + 1)}>
        Weiter
      </button>
    </nav>
  );
}

const MARKS: Record<string, string> = { review: "!", requested: "?", approved: "✓", blocked: "×" };

/** Status immer mit Zeichen und Text, nie nur als Farbe. */
export function StatusBadge({ status, label }: { status: string; label?: string }) {
  return (
    <span className={"badge " + status}>
      <span aria-hidden="true">{MARKS[status]}</span> {label ?? STATUS_NAMES[status] ?? status}
    </span>
  );
}

/** Dialog auf Basis von <dialog>: Fokusfalle und Escape übernimmt der Browser. */
export function Dialog({
  title,
  onClose,
  children,
}: {
  title: string;
  onClose: () => void;
  children: ReactNode;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  const id = useId();
  useEffect(() => {
    const dialog = ref.current;
    dialog?.showModal();
    return () => dialog?.close();
  }, []);
  return (
    <dialog
      ref={ref}
      aria-labelledby={id}
      onCancel={(e) => {
        e.preventDefault();
        onClose();
      }}
    >
      <div className="dialog-head">
        <h2 id={id}>{title}</h2>
        <button className="secondary" onClick={onClose}>
          Schließen
        </button>
      </div>
      {children}
    </dialog>
  );
}

export function Avatar({
  user,
  size = 36,
}: {
  user: Pick<User, "id" | "display_name" | "avatar_version">;
  size?: number;
}) {
  const style = { width: size, height: size, fontSize: Math.round(size * 0.38) };
  if (user.avatar_version)
    return (
      <img
        className="avatar"
        src={`/api/me/avatars/${user.id}?v=${encodeURIComponent(user.avatar_version)}`}
        alt=""
        style={style}
      />
    );
  const initials = user.display_name
    .split(/\s+/)
    .slice(0, 2)
    .map((s) => s[0]?.toUpperCase() ?? "")
    .join("");
  return (
    <span className="avatar" aria-hidden="true" style={style}>
      {initials || "?"}
    </span>
  );
}

export function RecoveryCodes({ codes }: { codes: string[] }) {
  return (
    <ul className="codes">
      {codes.map((c) => (
        <li key={c}>
          <code>{c}</code>
        </li>
      ))}
    </ul>
  );
}
