import { readdirSync, readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";

const root = "src/";
const css = readFileSync(root + "shared/tokens.css", "utf-8");
const [lightCss = "", darkCss = ""] = css.split(':root[data-theme="dark"]');
const read = (text: string) =>
  Object.fromEntries([...text.matchAll(/--([\w-]+): (#[0-9a-f]{6});/g)].map((m) => [m[1], m[2]]));
const light = read(lightCss);
const dark = { ...light, ...read(darkCss) };

function luminance(hex: string) {
  const [r = 0, g = 0, b = 0] = [1, 3, 5].map((i) => {
    const c = parseInt(hex.slice(i, i + 2), 16) / 255;
    return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}
function contrast(a = "", b = "") {
  const [x = 0, y = 0] = [luminance(a), luminance(b)].sort((p, q) => q - p);
  return (x + 0.05) / (y + 0.05);
}

describe.each([
  ["hell", light],
  ["dunkel", dark],
])("Farben %s", (_, c) => {
  it.each([
    ["nav-text", "nav"],
    ["nav-text", "nav-deep"],
    ["nav-text", "nav-active"],
    ["nav", "nav-text"],
    ["header-text", "header"],
    ["header-muted", "header"],
    ["text", "bg"],
    ["text", "surface"],
    ["muted", "bg"],
    ["muted", "surface"],
    ["brand", "surface"],
    ["brand-text", "brand"],
    ["ok", "ok-bg"],
    ["warn", "warn-bg"],
    ["err", "err-bg"],
    ["info", "info-bg"],
    ["danger-text", "danger"],
  ])("Schrift %s auf %s mindestens 4,5 : 1", (text, background) => {
    expect(contrast(c[text], c[background])).toBeGreaterThanOrEqual(4.5);
  });
  it.each([
    ["nav-line", "nav"],
    ["nav-text", "nav-active"],
    ["focus", "bg"],
    ["focus", "surface"],
    ["control", "surface"],
    ["chart", "surface"],
  ])("Bedienelement %s auf %s mindestens 3 : 1", (shape, background) => {
    expect(contrast(c[shape], c[background])).toBeGreaterThanOrEqual(3);
  });
});

it("Farbwerte stehen nur in tokens.css", () => {
  const files = readdirSync(root, { recursive: true, encoding: "utf-8" }).filter(
    (f) => /\.(css|tsx)$/.test(f) && !f.endsWith("tokens.css"),
  );
  expect(files.length).toBeGreaterThan(20);
  const found = files.filter((f) => /#[0-9a-f]{3,8}\b(?=[;\s"'])/i.test(readFileSync(root + f, "utf-8")));
  expect(found).toEqual([]);
});
