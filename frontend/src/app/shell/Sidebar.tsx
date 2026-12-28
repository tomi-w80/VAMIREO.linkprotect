import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link, useLocation } from "react-router-dom";
import { api } from "../client";
import { useSession } from "../session";
import { Icon } from "./Icon";
import { areas, INFO_NAV, isActive, type NavGroup } from "./nav";

const OPEN_KEY = "lp-nav-open";
const load = (): Record<string, boolean> => {
  try {
    return JSON.parse(localStorage.getItem(OPEN_KEY) ?? "{}") as Record<string, boolean>;
  } catch {
    return {};
  }
};

function Group({
  group,
  path,
  open,
  onToggle,
}: {
  group: NavGroup;
  path: string;
  open: boolean;
  onToggle: () => void;
}) {
  const id = "nav-" + group.id;
  return (
    <li>
      <button
        className="nav-entry"
        aria-expanded={open}
        aria-controls={id}
        title={group.label}
        onClick={onToggle}
      >
        <Icon name={group.icon} />
        <span className="nav-label">{group.label}</span>
        <Icon name={open ? "chevronDown" : "chevronRight"} size={16} className="chevron" />
      </button>
      <ul id={id} hidden={!open}>
        {group.items.map((i) => (
          <li key={i.to}>
            <Link className="nav-entry sub" to={i.to} aria-current={isActive(i, path) ? "page" : undefined}>
              {i.label}
            </Link>
          </li>
        ))}
      </ul>
    </li>
  );
}

export function Sidebar({
  collapsed,
  onCollapse,
}: {
  collapsed: boolean;
  onCollapse: (collapsed: boolean) => void;
}) {
  const { can, permissions } = useSession();
  const { pathname } = useLocation();
  const { work, sys } = areas(can, permissions);
  const inInfo = INFO_NAV.items.some((i) => isActive(i, pathname));
  const area = !sys.length
    ? "work"
    : !work.length || (pathname.startsWith("/sys/") && !inInfo)
      ? "sys"
      : "work";
  const groups = [...(area === "sys" ? sys : work), INFO_NAV];
  const current = groups.find((g) => g.items.some((i) => isActive(i, pathname)))?.id;
  const [open, setOpen] = useState(load);
  const apps = useQuery({
    queryKey: ["apps"],
    queryFn: () => api.get<{ name: string; url: string }[]>("/api/me/apps"),
  });

  // Die Gruppe der aktuellen Seite ist aufgeklappt, bis sie auf dieser Seite zugeklappt wird.
  const [closedOn, setClosedOn] = useState<string | null>(null);
  const isOpen = (id: string) => !collapsed && (id === current ? closedOn !== pathname : !!open[id]);

  const toggle = (id: string) => {
    const next = collapsed || !isOpen(id);
    if (collapsed) onCollapse(false);
    if (id === current) setClosedOn(next ? null : pathname);
    const saved = { ...open, [id]: next };
    setOpen(saved);
    localStorage.setItem(OPEN_KEY, JSON.stringify(saved));
  };
  return (
    <>
      <nav aria-label="Hauptnavigation">
        <ul className="nav-tabs">
          {work.length > 0 && (
            <li>
              <Link to={work[0]!.items[0]!.to} aria-current={area === "work" ? "true" : undefined}>
                <Icon name="linkprotect" size={24} />
                <span>Link Protect</span>
              </Link>
            </li>
          )}
          {sys.length > 0 && (
            <li>
              <Link to={sys[0]!.items[0]!.to} aria-current={area === "sys" ? "true" : undefined}>
                <Icon name="gear" size={24} />
                <span>sys</span>
              </Link>
            </li>
          )}
        </ul>
        <ul className="nav-list">
          {groups.map((g) => (
            <Group key={g.id} group={g} path={pathname} open={isOpen(g.id)} onToggle={() => toggle(g.id)} />
          ))}
        </ul>
      </nav>
      <div className="nav-foot">
        {!!apps.data?.length && (
          <nav aria-label="Weitere VAMIREO-Anwendungen">
            <ul className="nav-list">
              {apps.data.map((a) => (
                <li key={a.name + a.url}>
                  <a
                    className="nav-entry"
                    href={a.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    title={a.name}
                  >
                    <Icon name="external" size={18} />
                    <span className="nav-label">{a.name}</span>
                    <span className="sr-only"> (öffnet in neuem Tab)</span>
                  </a>
                </li>
              ))}
            </ul>
          </nav>
        )}
        <button
          className="nav-entry nav-collapse"
          aria-label={collapsed ? "Navigation ausklappen" : "Navigation einklappen"}
          title={collapsed ? "Navigation ausklappen" : "Navigation einklappen"}
          onClick={() => onCollapse(!collapsed)}
        >
          <Icon name={collapsed ? "expand" : "collapse"} />
          <span className="nav-label">Einklappen</span>
        </button>
      </div>
    </>
  );
}
