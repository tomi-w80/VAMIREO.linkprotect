import { describe, expect, it } from "vitest";
import { buckets, niceMax, type DayRow } from "./chart";
import { parseHosts } from "./RulesPage";

const row = (day: string, n: number): DayRow => ({
  day,
  registered: n,
  requested: 0,
  approved: 0,
  denied: 0,
  released: 0,
});

describe("Statistik", () => {
  it("fasst zusammen, ohne Werte zu verlieren", () => {
    const days = Array.from({ length: 90 }, (_, i) =>
      row(new Date(Date.UTC(2026, 9, 1 + i)).toISOString().slice(0, 10), 1),
    );
    const sum = (range: "30" | "90" | "365") =>
      buckets(days, range).reduce((s, b) => s + b.values.registered, 0);
    expect([sum("30"), sum("90"), sum("365")]).toEqual([90, 90, 90]);
    expect(buckets(days, "90")).toHaveLength(13);
    expect(buckets(days, "365")[0]).toMatchObject({ label: "01.10.2026 bis 31.10.2026" });
  });
  it("rundet die Achse auf glatte Werte", () => {
    expect([0, 1, 3, 10, 21, 470].map(niceMax)).toEqual([1, 1, 5, 10, 50, 500]);
  });
});

describe("Sperrliste", () => {
  it("liest einfache Listen und das hosts-Format", () => {
    expect(parseHosts("# Kommentar\nexample.org\r\n0.0.0.0 example.net # Quelle\n\nexample.org\n")).toEqual([
      "example.org",
      "example.net",
    ]);
  });
});
