# Testreport 0.2.0 – 28.12.2026

**Entwicklungsstand: Phase 2, Teilausbau – keine Produktionsabnahme.**

| Test | Ergebnis | Umgebung / Einschränkung |
|---|---|---|
| Backend: pytest | 24 bestanden | Python 3.12, SQLite; darunter neue Tests zu Passwortwechsel, TOTP/Replay, Recovery, Sitzungsfrist, Rate-Limits, Rechte-Trennung und Logo-Upload |
| Alembic Migration 0001 → 0002 → 0001 → 0002 → base | bestanden | SQLite-Testdatenbank |
| Frontend: TypeScript + Vite | Build erfolgreich | lokal Node 24, CI Node 22 |
| Vitest | 2 bestanden | lokale Unit-Tests |
| Playwright | 5 bestanden | Chromium, simulierte API-Antworten; Portal, Sys-Navigation, Passwortwechsel/MFA, Rechte, mobile Darstellung und Dark Mode |
| axe automatische Checks | keine Verstöße in geprüften Zuständen | keine vollständige WCAG-Abnahme |
| Logo-Virenscanner | Fehler werden abgewiesen, Logo bleibt erhalten | Scan im API-Test simuliert; echter ClamAV-Dienst und Signaturupdate noch nicht erprobt |
| GitHub CI 0.1.0 | erfolgreich | PostgreSQL, Frontend, Docker-Builds, kritischer Trivy-Scan; CI 0.2.0 separat prüfen |
| Compose mit ClamAV / PMG 9.1 MIME-Integration | nicht durchgeführt | keine lokale Docker-Engine; produktives PMG unverändert |
| AD/Kerberos/OIDC, SMTP, PWA, Backup, ZAP | nicht durchgeführt | Umsetzung und Abnahme folgen |

Keine realen Mitarbeiter- oder Maildaten verwendet. Bekannte Grenzen siehe Architektur und Anforderungsmatrix. Phase 2 ist nicht abgeschlossen. Ein Pilot-Release 0.1.0 ist kein Produktionsrelease; 0.2.0 bleibt in einem Entwicklungszweig.

CI 0.2.0 (erster Lauf, 52259800400): PostgreSQL-Backend, Frontend und Frontend-Image bestanden, Backend-Image-Scan meldete fünf kritische Befunde in Pillow 12.2.0. Pillow auf die von Trivy genannte korrigierte Version 13.0.0 angehoben; Bilddekodierung auf die erlaubten Formate eingeschränkt. Erneute CI erforderlich.
