import { describe, expect, it } from "vitest";
import { HELP } from "./help";
import { PAGES } from "./pages";
import { DOCS } from "./pages/info/docs";
import { headings } from "./pages/info/Markdown";

describe("Hilfe im Kontext", () => {
  it("verweist nur auf vorhandene Seiten und Handbuchabschnitte", () => {
    const anchors = (source: string) => headings(source).map((h) => h.id);
    for (const [path, target] of Object.entries(HELP)) {
      expect(
        PAGES.some((p) => p.path === path),
        path,
      ).toBe(true);
      const [page, anchor] = target.split("#");
      const source = page === "/sys/handbuch" ? DOCS.userHandbook : DOCS.adminHandbook;
      expect(anchors(source), path).toContain(anchor);
    }
  });
  it("deckt jede Seite außerhalb der Gruppe Info ab", () => {
    const info = ["/sys/software-info", "/sys/changelog", "/sys/handbuch"];
    const missing = PAGES.map((p) => p.path).filter((p) => !HELP[p] && !info.some((i) => p.startsWith(i)));
    expect(missing).toEqual([]);
  });
});
