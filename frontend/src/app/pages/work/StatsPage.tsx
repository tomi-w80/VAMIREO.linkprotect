import { useState } from "react";
import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { api } from "../../client";
import { fmtNumber } from "../../format";
import { ErrorBox, Field, PageHead, Table } from "../../ui";
import { buckets, METRICS, niceMax, UNIT, type Bucket, type DayRow, type Metric, type Range } from "./chart";

type Stats = {
  totals: Record<Metric, number>;
  series: DayRow[];
  top_domains: { domain: string; count: number }[];
};
const metrics = Object.keys(METRICS) as Metric[];

export default function StatsPage() {
  const [range, setRange] = useState<Range>("30");
  const { data, error, isPlaceholderData } = useQuery({
    queryKey: ["stats", range],
    queryFn: async () => ({ ...(await api.get<Stats>("/api/work/stats?days=" + range)), range }),
    placeholderData: keepPreviousData,
  });
  const rows = data ? buckets(data.series, data.range) : [];
  const most = Math.max(1, ...(data?.top_domains.map((d) => d.count) ?? []));
  return (
    <>
      <PageHead title="Statistik" intro="Reine Anzahlen ohne Bezug zu Personen oder einzelnen Adressen." />
      <div className="filters no-print">
        <Field label="Zeitraum">
          {(ids) => (
            <select {...ids} value={range} onChange={(e) => setRange(e.target.value as Range)}>
              <option value="30">Letzte 30 Tage</option>
              <option value="90">Letzte 90 Tage</option>
              <option value="365">Letzte 365 Tage</option>
            </select>
          )}
        </Field>
      </div>
      <ErrorBox error={error} />
      {data && (
        <div className={isPlaceholderData ? "refreshing" : undefined}>
          <div className="charts">
            {metrics.map((m) => (
              <Columns key={m} metric={m} total={data.totals[m]} rows={rows} unit={UNIT[data.range]} />
            ))}
          </div>
          <section className="card">
            <h2>Häufigste Domains</h2>
            <p className="muted">Anzahl derzeit verfügbarer geschützter Links, unabhängig vom Zeitraum.</p>
            {data.top_domains.length ? (
              <ol className="bars">
                {data.top_domains.map((d) => (
                  <li key={d.domain}>
                    <span className="bar-name">{d.domain}</span>
                    <span className="bar-track" aria-hidden="true">
                      <svg viewBox="0 0 100 12" preserveAspectRatio="none">
                        <rect width={(d.count / most) * 100} height="12" />
                      </svg>
                    </span>
                    <span className="bar-value">{fmtNumber(d.count)}</span>
                  </li>
                ))}
              </ol>
            ) : (
              <p>Keine Links vorhanden.</p>
            )}
          </section>
          <details className="card">
            <summary>Werte als Tabelle</summary>
            <Table label="Werte als Tabelle" head={["Zeitraum", ...metrics.map((m) => METRICS[m])]}>
              {rows.map((r) => (
                <tr key={r.label}>
                  <th scope="row">{r.label}</th>
                  {metrics.map((m) => (
                    <td key={m}>{fmtNumber(r.values[m])}</td>
                  ))}
                </tr>
              ))}
            </Table>
          </details>
        </div>
      )}
    </>
  );
}

const W = 320;
const H = 120;

/** Eine Kennzahl je Diagramm: die Größenordnungen unterscheiden sich zu stark für eine gemeinsame Achse. */
function Columns({
  metric,
  total,
  rows,
  unit,
}: {
  metric: Metric;
  total: number;
  rows: Bucket[];
  unit: string;
}) {
  const [active, setActive] = useState<number | null>(null);
  const top = niceMax(Math.max(...rows.map((r) => r.values[metric])));
  const band = W / rows.length;
  const width = Math.min(24, band - 2);
  const current = active === null ? undefined : rows[active];
  const move = (e: React.KeyboardEvent) => {
    const step = { ArrowLeft: -1, ArrowRight: 1 }[e.key];
    if (!step) return;
    e.preventDefault();
    setActive((i) => Math.min(rows.length - 1, Math.max(0, (i ?? rows.length - 1) + step)));
  };
  return (
    <figure className="card chart">
      <figcaption>
        <span>{METRICS[metric]}</span>
        <strong>{fmtNumber(total)}</strong>
        <small aria-live="polite">
          {current ? (
            <>
              <b>{fmtNumber(current.values[metric])}</b> · {current.label}
            </>
          ) : (
            unit
          )}
        </small>
      </figcaption>
      <div
        className="plot"
        role="img"
        aria-label={`${METRICS[metric]}, ${unit}: insgesamt ${fmtNumber(total)}. Einzelwerte mit den Pfeiltasten oder in der Tabelle unten.`}
        tabIndex={0}
        onKeyDown={move}
        onFocus={() => setActive((i) => i ?? rows.length - 1)}
        onBlur={() => setActive(null)}
        onPointerLeave={() => setActive(null)}
      >
        <span className="tick top">{fmtNumber(top)}</span>
        <span className="tick bottom">0</span>
        <svg viewBox={`0 0 ${W} ${H}`} aria-hidden="true">
          <line className="grid" x1="0" x2={W} y1="0.5" y2="0.5" />
          <line className="grid" x1="0" x2={W} y1={H / 2} y2={H / 2} />
          {rows.map((r, i) => {
            const h = (r.values[metric] / top) * H;
            const x = i * band + (band - width) / 2;
            const radius = Math.min(4, h, width / 2);
            return (
              <g key={r.label} onPointerEnter={() => setActive(i)}>
                <rect className="hit" x={i * band} width={band} height={H} />
                {h > 0 && (
                  <path
                    className={active === i ? "mark active" : "mark"}
                    d={`M${x} ${H}V${H - h + radius}q0 ${-radius} ${radius} ${-radius}h${width - 2 * radius}q${radius} 0 ${radius} ${radius}V${H}z`}
                  />
                )}
              </g>
            );
          })}
          <line className="axis" x1="0" x2={W} y1={H - 0.5} y2={H - 0.5} />
        </svg>
      </div>
      <div className="chart-range" aria-hidden="true">
        <span>{rows[0]?.label.split(" ")[0]}</span>
        <span>{rows.at(-1)?.label.split(" ").at(-1)}</span>
      </div>
    </figure>
  );
}
