import { useEffect } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { BrandLogo, useBranding } from "../../shared/branding";
import { api } from "../client";
import { fmtTime } from "../format";
import { useInstallPrompt } from "../pwa";
import { useSession } from "../session";
import { Avatar, ErrorBox, useAction } from "../ui";
import { Disclosure } from "./Disclosure";
import { Icon } from "./Icon";

type Notice = { id: number; kind: string; text: string; target: string; created_at: string; read: boolean };

/** Ziele der Benachrichtigungen sind vollständige Pfade; innerhalb der Anwendung zählt der Teil nach /app. */
const inApp = (target: string): string => target.replace(/^\/app(?=\/|$)/, "") || "/";

function Notifications() {
  const { pathname } = useLocation();
  const client = useQueryClient();
  const navigate = useNavigate();
  const list = useQuery({
    queryKey: ["notifications"],
    queryFn: () =>
      api.get<{ unread: number; items: Notice[] }>("/api/me/notifications", { background: true }),
    refetchInterval: 60_000,
  });
  useEffect(() => {
    void client.invalidateQueries({ queryKey: ["notifications"] });
  }, [pathname, client]);
  const readAll = useAction(() => api.post("/api/me/notifications/read"), ["notifications"]);
  const readOne = useAction((id: number) => api.post(`/api/me/notifications/${id}/read`), ["notifications"]);
  const unread = list.data?.unread ?? 0;
  return (
    <Disclosure
      buttonClass="icon-btn"
      buttonLabel={unread ? `Benachrichtigungen, ${unread} ungelesen` : "Benachrichtigungen"}
      title="Benachrichtigungen"
      panelLabel="Benachrichtigungen"
      button={
        <>
          <Icon name="bell" size={22} />
          {unread > 0 && (
            <span className="count" aria-hidden="true">
              {unread > 99 ? "99+" : unread}
            </span>
          )}
        </>
      }
    >
      {(close) => (
        <>
          <strong>Benachrichtigungen</strong>
          <ErrorBox error={list.error ?? readAll.error} />
          {list.data?.items.length ? (
            <ul className="notices">
              {list.data.items.map((n) => (
                <li key={n.id}>
                  <button
                    className={n.read ? "notice" : "notice unread"}
                    onClick={() => {
                      if (!n.read) readOne.mutate(n.id);
                      close();
                      navigate(inApp(n.target));
                    }}
                  >
                    {!n.read && <span className="sr-only">Ungelesen: </span>}
                    {n.text}
                    <small>{fmtTime(n.created_at)}</small>
                  </button>
                </li>
              ))}
            </ul>
          ) : (
            <p className="muted">Keine Benachrichtigungen.</p>
          )}
          {unread > 0 && (
            <button className="secondary" disabled={readAll.isPending} onClick={() => readAll.mutate()}>
              Alle als gelesen markieren
            </button>
          )}
        </>
      )}
    </Disclosure>
  );
}

const SIGN_IN = { local: "Lokales Konto", ldap: "AD-Konto", kerberos: "AD-Konto (Windows-Anmeldung)" };

function Profile() {
  const { user, auth_method, role_name, logout } = useSession();
  const install = useInstallPrompt();
  const leave = useAction(logout);
  return (
    <Disclosure
      buttonClass="icon-btn"
      buttonLabel="Profilmenü"
      title={user.display_name}
      panelLabel="Profilmenü"
      button={<Avatar user={user} />}
    >
      {(close) => (
        <>
          <strong>{user.display_name}</strong>
          <small>
            {SIGN_IN[auth_method ?? (user.source === "ad" ? "ldap" : "local")]} · {role_name}
          </small>
          <Link className="button secondary" to="/einstellungen" onClick={close}>
            <Icon name="gear" size={18} /> Benutzereinstellungen
          </Link>
          <Link className="button secondary" to="/sys/software-info" onClick={close}>
            <Icon name="info" size={18} /> Info und Handbuch
          </Link>
          {install && (
            <button className="secondary" onClick={() => void install()}>
              <Icon name="install" size={18} /> Als App installieren
            </button>
          )}
          <button className="secondary" disabled={leave.isPending} onClick={() => leave.mutate()}>
            <Icon name="logout" size={18} /> Abmelden
          </button>
          <ErrorBox error={leave.error} />
        </>
      )}
    </Disclosure>
  );
}

export function Topbar({ drawer, onDrawer }: { drawer: boolean; onDrawer: () => void }) {
  const { data } = useBranding();
  return (
    <header className="topbar">
      <button
        className="icon-btn menu-btn"
        aria-label={drawer ? "Navigation schließen" : "Navigation öffnen"}
        aria-expanded={drawer}
        aria-controls="seitennavigation"
        onClick={onDrawer}
      >
        <Icon name="menu" size={22} />
      </button>
      <Link to="/" className="topbar-home" aria-label="Zur Startseite">
        <BrandLogo className="brand-logo" />
        <span className="topbar-name">
          <b>VAMIREO.linkprotect</b>
          {data?.name && <small>{data.name}</small>}
        </span>
      </Link>
      <div className="topbar-actions">
        <Notifications />
        <Link
          className="icon-btn"
          to="/einstellungen"
          aria-label="Benutzereinstellungen"
          title="Benutzereinstellungen"
        >
          <Icon name="gear" size={22} />
        </Link>
        <Profile />
      </div>
    </header>
  );
}
