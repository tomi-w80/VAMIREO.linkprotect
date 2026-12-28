/* Farbschema vor dem ersten Zeichnen setzen (eigene Datei wegen der Content-Security-Policy). */
(function () {
  var t = null;
  try {
    t = localStorage.getItem("lp-theme");
  } catch (e) {
    /* Speicher gesperrt: Gerätevorgabe verwenden */
  }
  if (t !== "light" && t !== "dark")
    t = matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
  document.documentElement.dataset.theme = t;
})();
