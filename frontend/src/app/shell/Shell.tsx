import { Component, Suspense, useEffect, useRef, useState, type ReactNode } from "react";
import { Link, Navigate, Route, Routes, useLocation } from "react-router-dom";
import { PAGES, type PageDef } from "../pages";
import { useSession } from "../session";
import { PageHead } from "../ui";
import { startPage } from "./nav";
import { Sidebar } from "./Sidebar";
import { Topbar } from "./Topbar";
import { UpdateBanner } from "./UpdateBanner";

const COLLAPSED_KEY = "lp-nav-collapsed";

/** Fängt vor allem Programmteile ab, die nach einem Update auf dem Server nicht mehr vorhanden sind. */
class PageBoundary extends Component<{ children: ReactNode }, { failed: boolean }> {
  state = { failed: false };
  static getDerivedStateFromError() {
    return { failed: true };
  }
  render() {
    if (!this.state.failed) return this.props.children;
    return (
      <section className="card">
        <h1>Seite konnte nicht geladen werden</h1>
        <p>Möglicherweise wurde die Anwendung aktualisiert. Bitte laden Sie die Seite neu.</p>
        <button onClick={() => window.location.reload()}>Neu laden</button>
      </section>
    );
  }
}

function Message({ title, text }: { title: string; text: string }) {
  return (
    <>
      <PageHead title={title} intro={text} />
      <Link className="button" to="/">
        Zur Startseite
      </Link>
    </>
  );
}

function Guarded({ def }: { def: PageDef }) {
  const { can } = useSession();
  if (!can(def.perm))
    return <Message title="Kein Zugriff" text="Für diese Seite fehlt Ihnen die Berechtigung." />;
  return <def.page />;
}

export function Shell() {
  const { can, permissions } = useSession();
  const { pathname } = useLocation();
  // Merkt sich die Seite, auf der die Schublade geöffnet wurde: ein Seitenwechsel schließt sie damit.
  const [drawerOn, setDrawerOn] = useState<string | null>(null);
  const drawer = drawerOn === pathname;
  const [collapsed, setCollapsed] = useState(() => localStorage.getItem(COLLAPSED_KEY) === "1");
  const main = useRef<HTMLElement>(null);
  const first = useRef(true);

  useEffect(() => localStorage.setItem(COLLAPSED_KEY, collapsed ? "1" : "0"), [collapsed]);
  // Nach einem Seitenwechsel beginnt auch die Vorlesereihenfolge beim neuen Inhalt.
  useEffect(() => {
    if (!first.current && !window.location.hash) {
      main.current?.focus({ preventScroll: true });
      window.scrollTo(0, 0);
    }
    first.current = false;
  }, [pathname]);
  useEffect(() => {
    if (!drawer) return;
    const close = (e: KeyboardEvent) => e.key === "Escape" && setDrawerOn(null);
    document.addEventListener("keydown", close);
    return () => document.removeEventListener("keydown", close);
  }, [drawer]);

  return (
    <div className="shell">
      <a className="skip-link" href="#inhalt">
        Zum Inhalt springen
      </a>
      <Topbar drawer={drawer} onDrawer={() => setDrawerOn(drawer ? null : pathname)} />
      <div className="shell-body">
        <aside
          id="seitennavigation"
          className={"sidebar" + (collapsed && !drawer ? " collapsed" : "") + (drawer ? " open" : "")}
        >
          <Sidebar collapsed={collapsed && !drawer} onCollapse={setCollapsed} />
        </aside>
        {drawer && <div className="backdrop" onClick={() => setDrawerOn(null)} />}
        <main id="inhalt" ref={main} tabIndex={-1}>
          <UpdateBanner />
          <PageBoundary key={pathname}>
            <Suspense fallback={<p role="status">Lädt…</p>}>
              <Routes>
                <Route path="/" element={<Navigate to={startPage(can, permissions)} replace />} />
                {PAGES.map((def) => (
                  <Route key={def.path} path={def.path} element={<Guarded def={def} />} />
                ))}
                <Route
                  path="*"
                  element={<Message title="Seite nicht gefunden" text="Diese Adresse gibt es nicht." />}
                />
              </Routes>
            </Suspense>
          </PageBoundary>
        </main>
      </div>
    </div>
  );
}
