/**
 * Projektunterlagen, die beim Build aus dem Repository übernommen werden (keine Laufzeitabhängigkeit).
 * Quelle der Wahrheit bleiben die Dateien im Repository; diese Seiten zeigen sie nur an.
 */
import adminHandbook from "../../../../../docs/ADMINISTRATION.md?raw";
import userHandbook from "../../../../../docs/BENUTZERHANDBUCH.md?raw";
import changelog from "../../../../../CHANGELOG.md?raw";

export const DOCS = { adminHandbook, userHandbook };
export const APP_VERSION = __APP_VERSION__;

export interface Release {
  version: string;
  date: string;
  body: string;
}

/** Zerlegt den Changelog in Versionen (Überschriften „## [x.y.z] – Datum“). */
export function releases(): Release[] {
  return changelog
    .split(/^## /m)
    .slice(1)
    .map((part) => {
      const [head = "", ...rest] = part.split("\n");
      const m = /^\[([^\]]+)\]\s*(?:[–-]\s*(.+))?$/.exec(head.trim());
      return { version: m?.[1] ?? head.trim(), date: m?.[2]?.trim() ?? "", body: rest.join("\n").trim() };
    })
    .filter((r) => r.body !== "");
}
