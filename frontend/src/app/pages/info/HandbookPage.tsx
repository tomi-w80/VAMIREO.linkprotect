import { BrandLogo } from "../../../shared/branding";
import { useEffect, useId, useMemo, useState } from "react";
import { Link, NavLink, useLocation, useParams } from "react-router-dom";
import { Icon } from "../../shell/Icon";
import { APP_VERSION, DOCS, releases } from "./docs";
import { useSession } from "../../session";
import { PageHead } from "../../ui";
import { headings, Markdown, slug } from "./Markdown";
import { highlight, search, sections } from "./search";

const BOOKS = {
  "": {
    title: "Benutzerhandbuch",
    intro: "Geschützte Links verstehen, Freigaben anfragen, Links prüfen.",
    source: DOCS.userHandbook,
    path: "/sys/handbuch",
  },
  administration: {
    title: "Administrationshandbuch",
    intro: "Einrichtung und Verwaltung: Benutzer, Rollen, Anbindungen, E-Mail und Betrieb.",
    source: DOCS.adminHandbook,
    path: "/sys/handbuch/administration",
  },
} as const;

/** Entfernt die erste Überschrift (Dokumenttitel); die Seite hat ihre eigene. */
function body(source: string): string {
  return source.replace(/^# .*\n/, "");
}

const INDEX = Object.values(BOOKS).map((b) => ({ book: b, sections: sections(body(b.source)) }));
const MAX_HITS = 30;

function Marked({ text, query }: { text: string; query: string }) {
  return (
    <>
      {highlight(text, query).map((part, i) => (part.match ? <mark key={i}>{part.text}</mark> : part.text))}
    </>
  );
}

/** Suche über die sichtbaren Handbücher; Treffer verlinken auf den Abschnitt. */
function HandbookSearch({ admin }: { admin: boolean }) {
  const [query, setQuery] = useState("");
  const inputId = useId();
  const q = query.trim();
  const results = useMemo(
    () =>
      q.length < 2
        ? []
        : INDEX.filter(({ book }) => admin || book === BOOKS[""]).flatMap(({ book, sections: s }) =>
            search(s, q).map((hit) => ({ book, hit })),
          ),
    [q, admin],
  );
  const total = results.length;
  return (
    <section className="card handbook-search no-print" aria-label="Suche im Handbuch">
      <form role="search" onSubmit={(e) => e.preventDefault()}>
        <label htmlFor={inputId}>Im Handbuch suchen</label>
        <input
          id={inputId}
          type="search"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="z. B. Freigabe, Zwei-Faktor, Regeln"
          autoComplete="off"
        />
      </form>
      <p className="small muted" aria-live="polite">
        {q.length === 0
          ? "Mehrere Wörter müssen alle vorkommen."
          : q.length < 2
            ? "Bitte mindestens zwei Zeichen eingeben."
            : total === 0
              ? "Keine Treffer."
              : `${total} ${total === 1 ? "Abschnitt" : "Abschnitte"} gefunden${total > MAX_HITS ? `, die ersten ${MAX_HITS} werden angezeigt` : ""}.`}
      </p>
      {total > 0 && (
        <ol className="plain search-hits">
          {results.slice(0, MAX_HITS).map(({ book, hit }) => (
            <li key={`${book.path}#${hit.section.id}`}>
              <Link to={{ pathname: book.path, hash: `#${hit.section.id}` }}>
                <Marked text={hit.section.title} query={q} />
              </Link>
              <span className="small muted"> – {book.title}</span>
              {hit.snippet && (
                <p className="small">
                  <Marked text={hit.snippet} query={q} />
                </p>
              )}
            </li>
          ))}
        </ol>
      )}
    </section>
  );
}

/** Kapitel (Überschriften der Ebene 2) einzeln, damit sich auch nur eines drucken lässt. */
export function chapters(source: string): { id: string; title: string; source: string }[] {
  const starts = headings(source).filter((h) => h.level === 2);
  const lines = source.split("\n");
  const at = starts.map((h) => lines.findIndex((l) => l.startsWith("## ") && slug(l.slice(3)) === h.id));
  return [
    { id: "", title: "", source: lines.slice(0, at[0] ?? lines.length).join("\n") },
    ...starts.map((h, i) => ({ id: h.id, title: h.text, source: lines.slice(at[i], at[i + 1]).join("\n") })),
  ];
}

/** Fortlaufend gepflegtes Handbuch (docs/BENUTZERHANDBUCH.md, docs/ADMINISTRATION.md). */
export default function HandbookPage() {
  const { book = "" } = useParams();
  const { hash } = useLocation();
  const admin = useSession().permissions.some((p) => p.startsWith("sys."));
  const current = admin && book === "administration" ? BOOKS.administration : BOOKS[""];
  const text = body(current.source);
  const toc = headings(text);
  const parts = chapters(text);
  const [picked, setPicked] = useState("");
  const chapter = parts.some((p) => p.id === picked) ? picked : "";

  // Sprung zum Abschnitt nach einem Suchtreffer (auch in das andere Handbuch).
  useEffect(() => {
    if (!hash) return;
    const target = document.getElementById(decodeURIComponent(hash.slice(1)));
    if (target) {
      target.scrollIntoView();
      target.setAttribute("tabindex", "-1");
      target.focus({ preventScroll: true });
    }
  }, [hash, current]);

  return (
    <>
      <PageHead title={current.title} intro={current.intro}>
        <select aria-label="Umfang des Ausdrucks" value={chapter} onChange={(e) => setPicked(e.target.value)}>
          <option value="">Ganzes Handbuch</option>
          {parts
            .filter((p) => p.id)
            .map((p) => (
              <option key={p.id} value={p.id}>
                {p.title}
              </option>
            ))}
        </select>
        <button type="button" className="secondary" onClick={() => window.print()}>
          <Icon name="print" /> Drucken / als PDF speichern
        </button>
      </PageHead>
      <BrandLogo product className="info-logo" />
      <p className="small muted">
        Version {APP_VERSION}, Stand {releases()[0]?.date.split("-").reverse().join(".")}
      </p>
      {admin && (
        <nav className="tabs no-print" aria-label="Handbücher">
          <NavLink end to="/sys/handbuch">
            Benutzerhandbuch
          </NavLink>
          <NavLink to="/sys/handbuch/administration">Administrationshandbuch</NavLink>
        </nav>
      )}
      <HandbookSearch admin={admin} />
      <div className="handbook">
        <nav className={`card handbook-toc${chapter ? " no-print" : ""}`} aria-label="Inhalt">
          <h2>Inhalt</h2>
          <ul>
            {toc.map((h) => (
              <li key={h.id} className={h.level === 3 ? "sub" : undefined}>
                <a href={`#${h.id}`}>{h.text}</a>
              </li>
            ))}
          </ul>
        </nav>
        <article className="card handbook-body">
          {parts.map((p) => (
            <div key={p.id} className={chapter && chapter !== p.id ? "no-print" : undefined}>
              <Markdown source={p.source} />
            </div>
          ))}
        </article>
      </div>
    </>
  );
}
