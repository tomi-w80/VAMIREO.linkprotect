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


## AD-/LDAP-Teilausbau

- 31 lokale Backend-Tests bestanden; zwei zusätzliche Samba-Integrationstests ohne Testcontainer lokal bewusst übersprungen.
- Echter lokaler TLS-Handshake mit synthetischen Zertifikaten: gültiges Zertifikat lässt erst danach den Bind zu; falscher Hostname, fremde CA und abgelaufenes Serverzertifikat werden vor dem Bind abgewiesen.
- Simulierte Directory-Antworten in API-Tests: Gruppenausschluss, Erstlogin, lokale Namenskollision ohne Directory-Fallback, objectGUID-Rename, Sys-Rechte-Sperre, Import/Rollenkopie, bestätigte Umstellung, Konfigurationswiderruf und AD-Ausfall.
- SQLite-Migrationszyklus 0002 → 0003 → 0002 → 0003 → base erfolgreich; PostgreSQL-CI separat.
- Neuer verpflichtender CI-Job für echte LDAPS- und STARTTLS-Tests gegen einen synthetischen lokalen Samba-AD-Testcontainer. Ergebnis offen; keine Abnahme im echten AD.
- Frontend-Build erfolgreich, 2 Vitest-Tests und 7 Playwright-Tests bestanden (Chromium aus npm-Browserpaket, simulierte API-Antworten); AD-Konfigurations-/Verbindungstest-Oberfläche, leerer Passwortwert bei bestehendem Bind-Passwort, AD-Profil ohne lokale Passwortänderung sowie axe in geprüften Zuständen.


## Windows-Anmeldung (Kerberos) – Teilausbau

- Lokal: 33 Backend-Tests bestanden (SQLite); drei Samba-Tests sind ohne Test-AD bewusst übersprungen. Neue Tests: MIT-Keytab-Parser (AES/RC4, beschädigte Dateien), Konfiguration, Realm, Fremdherkunft, Negotiate-Challenge, NTLM-Ablehnung, atomarer Replay-Hash, Gruppenregel, lokale Kontokollision und unabhängiger Sitzungswiderruf.
- Lokal: Alembic 0004 Upgrade, Downgrade auf 0003, erneutes Upgrade und Downgrade bis base bestanden (SQLite).
- Frontend-Build und 2 Vitest-Tests erfolgreich, 9 Playwright-Tests bestanden. Windows-UI mit simulierten API-Antworten: automatischer Fehlversuch, manuelle Anmeldung, Abmelde-Unterdrückung und Keytab-Metadaten.
- CI erweitert: echtes SPNEGO mit synthetischen Samba-KDC-Tickets, direkte/verschachtelte Gruppenzugehörigkeit, Mutual Authentication, Replay und Ausschluss fremder Gruppen. CI-Ergebnis für diesen Commit separat im PR prüfen.
- Nicht getestet: echter Windows-/Terminalserver-Browser, Produktiv-AD, produktive TLS-Proxies, Compose mit ClamAV und PMG 9.1. Keine Produktionsabnahme.

Erster Kerberos-CI-Lauf 52269137124: beide Images und Frontend bestanden; PostgreSQL-Replay-Test und Samba-Keytab-Parser fehlgeschlagen. Korrektur: explizites INSERT RETURNING statt treiberabhängigem rowcount; MIT-Keytab-v2-Record-Padding/Heimdal-Erweiterung und EOF-Markierung berücksichtigen. Neue CI erforderlich.

Zweiter Kerberos-CI-Lauf 52269712748: PostgreSQL, Frontend und beide Images bestanden; Samba-Keytab mit AES128/256 erkannt. Native SPNEGO-Ticketannahme scheiterte noch, GSSAPI-Acceptor an die Recruiting-Referenz angepasst (Kerberos-Prüfung des ausgehandelten Mechanismus bleibt zwingend), Test der nativen Verbindung separat ergänzt. Neue CI erforderlich.
