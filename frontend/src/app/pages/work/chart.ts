export type DayRow = { day: string } & Record<Metric, number>;
export const METRICS = {
  registered: "Geschützte Links",
  requested: "Prüfungen angefragt",
  approved: "Links freigegeben",
  denied: "Links gesperrt",
  released: "Externe Seiten geöffnet",
} as const;
export type Metric = keyof typeof METRICS;
export type Range = "30" | "90" | "365";
export const UNIT: Record<Range, string> = { "30": "je Tag", "90": "je Woche", "365": "je Monat" };
export type Bucket = { label: string; values: Record<Metric, number> };

const de = (day: string) => day.split("-").reverse().join(".");

/** Fasst Tageswerte zu Tagen, Wochen (je 7 Tage) oder Kalendermonaten zusammen, damit Säulen lesbar bleiben. */
export function buckets(series: DayRow[], range: Range): Bucket[] {
  const groups = new Map<string, DayRow[]>();
  series.forEach((row, i) => {
    const key = range === "30" ? row.day : range === "90" ? String(Math.floor(i / 7)) : row.day.slice(0, 7);
    groups.set(key, [...(groups.get(key) ?? []), row]);
  });
  return [...groups.values()].map((rows) => {
    const first = rows[0]!.day;
    const last = rows.at(-1)!.day;
    const values = {} as Record<Metric, number>;
    for (const m of Object.keys(METRICS) as Metric[]) values[m] = rows.reduce((sum, r) => sum + r[m], 0);
    return { label: first === last ? de(first) : `${de(first)} bis ${de(last)}`, values };
  });
}

/** Kleinster „glatter“ Achsenwert über dem Höchstwert: 1, 2, 5, 10, 20, 50 … */
export function niceMax(value: number): number {
  if (value <= 1) return 1;
  const base = 10 ** Math.floor(Math.log10(value));
  return [1, 2, 5, 10].map((f) => f * base).find((n) => n >= value)!;
}
