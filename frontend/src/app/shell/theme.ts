import { useSyncExternalStore } from "react";

export type Theme = "auto" | "light" | "dark";
const KEY = "lp-theme"; // auch in public/app/theme-init.js
const listeners = new Set<() => void>();
const media = () => window.matchMedia("(prefers-color-scheme: dark)");

function read(): Theme {
  const stored = localStorage.getItem(KEY);
  return stored === "light" || stored === "dark" ? stored : "auto";
}
export function applyTheme(): void {
  const theme = read();
  document.documentElement.dataset.theme = theme === "auto" ? (media().matches ? "dark" : "light") : theme;
}
export function watchDeviceTheme(): void {
  applyTheme();
  media().addEventListener("change", applyTheme);
}
export function useTheme(): [Theme, (theme: Theme) => void] {
  const theme = useSyncExternalStore((notify) => {
    listeners.add(notify);
    return () => listeners.delete(notify);
  }, read);
  return [
    theme,
    (next) => {
      localStorage.setItem(KEY, next);
      applyTheme();
      listeners.forEach((l) => l());
    },
  ];
}
