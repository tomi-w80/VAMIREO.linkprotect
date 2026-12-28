# VAMIREO.linkprotect

**Entwicklungsstand 0.2.0 – Phase 2 (Teilausbau), nicht produktionsbereit.**

Selbst gehosteter Linkschutz für externe E-Mails. Er unterbricht einen Linkaufruf auf einem eigenen Portal, zeigt die entschärfte Ziel-Domain und ermöglicht die Anforderung einer IT-Prüfung. Das Portal ruft unbekannte Ziele nicht selbst auf und gibt sie standardmäßig nicht frei. Keine externen Prüfdienste.

## Stand dieser Version

- FastAPI, PostgreSQL 17 / SQLAlchemy / Alembic, React 19 / TypeScript / Vite / TanStack Query.
- Registrierungs-API mit Gateway-Schlüssel; verschlüsselte Ziel-URLs, signierte und ablaufende Referenzen.
- Warnportal mit dem bereitgestellten VAMIREO-Produktlogo, Freigabeanfrage, Sperre und expliziter Weiterleitung nach Freigabe.
- Pilotverwaltung per privilegierter Container-CLI: Anträge, Einzelfreigabe, exakte Domainregeln, Löschung abgelaufener Links.
- Sys-Weboberfläche unter `/app`: lokale Konten mit verpflichtendem Passwortwechsel und TOTP, Benutzerverwaltung, feste getrennte Rollen, Audit, Organisation und austauschbares Logo.
- Logo-Upload mit ClamAV-Pflichtprüfung und serverseitiger Bildvalidierung; Produktlogo als Rückfall.
- Fachliche Einzelfreigabe in separater Reviewer-Oberfläche.
- AD-Anmeldung per LDAPS/STARTTLS, einmalige Zuordnung über objectGUID, genau eine Zugangsgruppe, serverseitige Sitzungsnachprüfung und Sys-Konfiguration mit Verbindungstest (noch keine Abnahme im echten AD).
- Optionale Windows-Anmeldung per SPNEGO/Kerberos, AES-Keytab als Docker-Secret, Ticket-Replay-Schutz, lokaler 2FA-Fallback. Terminalserver-Abnahme steht aus.
- Docker-Compose-Entwurf, Tests, CI und GHCR-Publikation bei freigegebenen Versionstags.
- Perl-Adapter zum isolierten Testen mit PMG 9.1. Die laufende Defang-Konfiguration wird **nicht** verändert.

**Noch offen:** vollständige Sys-Pflichtfunktionen einschließlich frei definierbarer Rollen, OIDC, SMTP, E-Mail-Worker, vollständiges Audit und automatisierte Löschung, Backup/Restore sowie produktive PMG-MIME-Integration und Abnahme (einschließlich AD). Bis dahin nur isolierte Tests mit fiktiven Links. Keine Nutzung durch Mitarbeitende.

## Dokumentation

- [Installation für Pilottest](docs/INSTALLATION.md)
- [Pflichtenheft](docs/PFLICHTENHEFT_VAMIREO_linkprotect.md)
- [Architektur](docs/ARCHITEKTUR.md)
- [Entwicklungsplan](docs/ENTWICKLUNGSPLAN.md)
- [Anforderungsmatrix](docs/ANFORDERUNGSMATRIX.md)
- [Testreport](docs/TESTREPORT.md)
- [VAMIREO.sys – verbindliche Anforderungen (einzige gültige Fassung)](https://github.com/tomi-w80/VAMIREO.sys/blob/main/TECHNISCHE_ANFORDERUNGEN_VAMIREO.md)

GPL-3.0-or-later. Siehe LICENSE. Kein produktionsreifes Release.
