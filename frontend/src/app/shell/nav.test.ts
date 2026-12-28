import { describe, expect, it } from "vitest";
import { PAGES } from "../pages";
import { areas, INFO_NAV, isActive, startPage, SYS_NAV, WORK_NAV } from "./nav";

const items = [...WORK_NAV, ...SYS_NAV, INFO_NAV].flatMap((g) => g.items);

describe("Navigation", () => {
  it("führt mit jedem Punkt zu einer Seite mit demselben Recht", () => {
    for (const item of items) {
      const page = PAGES.find((p) => p.path === item.to);
      expect(page, item.to).toBeDefined();
      expect(page?.perm, item.to).toBe(item.perm);
    }
  });
  it("erreicht jede Seite, außer sie hat einen eigenen Einstieg in Kopfzeile oder Handbuch", () => {
    const reachable = new Set([...items.map((i) => i.to), "/einstellungen", "/sys/handbuch/:book"]);
    expect(PAGES.map((p) => p.path).filter((p) => !reachable.has(p))).toEqual([]);
  });
  it("verlangt für alle Sys-Seiten außer Info ein Sys-Recht", () => {
    const info = INFO_NAV.items.map((i) => i.to);
    for (const p of PAGES.filter(
      (x) => x.path.startsWith("/sys/") && !info.some((i) => x.path.startsWith(i)),
    ))
      expect(p.perm, p.path).toMatch(/^sys\./);
  });
  it("hält die Sys-Gliederung aus VAMIREO.sys ein", () => {
    expect(SYS_NAV.map((g) => g.label)).toEqual([
      "Benutzer und Rechte",
      "Organisation",
      "Anbindungen",
      "System",
    ]);
    expect(INFO_NAV.items.map((i) => i.label)).toEqual(["Software-Info", "Changelog", "Handbuch"]);
  });
  it("trennt Sys und Fachbereich und öffnet die passende Startseite", () => {
    const as = (permissions: string[]) => {
      const can = (p?: string) => !p || permissions.includes(p);
      return { ...areas(can, permissions), start: startPage(can, permissions) };
    };
    expect(as(["sys.audit.read"])).toMatchObject({ work: [], start: "/sys/audit" });
    expect(as(["link.read"]).sys).toEqual([]);
    expect(as(["link.read"]).start).toBe("/uebersicht");
    expect(as([]).start).toBe("/anfragen");
  });
  it("markiert auch Unterseiten als aktiv", () => {
    expect(isActive({ to: "/sys/handbuch", label: "" }, "/sys/handbuch/administration")).toBe(true);
    expect(isActive({ to: "/links", label: "" }, "/linksammlung")).toBe(false);
  });
});
