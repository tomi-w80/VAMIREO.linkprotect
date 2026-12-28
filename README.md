# VAMIREO.linkprotect

**Entwicklungsstand 0.1.0 – Phase 1, nicht produktionsbereit.**

Selbst gehosteter Linkschutz für externe E-Mails. Er unterbricht einen Linkaufruf auf einem eigenen Portal, zeigt die entschärfte Ziel-Domain und ermöglicht die Anforderung einer IT-Prüfung. Das Portal ruft unbekannte Ziele nicht selbst auf und gibt sie standardmäßig nicht frei. Keine externen Prüfdienste.

## Stand dieser Version

- FastAPI, PostgreSQL 17 / SQLAlchemy / Alembic, React 19 / TypeScript / Vite / TanStack Query.
- Registrierungs-API mit Gateway-Schlüssel; verschlüsselte Ziel-URLs, signierte und ablaufende Referenzen.
- Warnportal mit dem bereitgestellten VAMIREO-Produktlogo, Freigabeanfrage, Sperre und expliziter Weiterleitung nach Freigabe.
- Pilotverwaltung per privilegierter Container-CLI: Anträge, Einzelfreigabe, exakte Domainregeln, Löschung abgelaufener Links.
- Docker-Compose-Entwurf, Tests, CI und GHCR-Publikation bei Versionstags nach Abnahme.
- Perl-Adapter zum isolierten Testen mit PMG 9.1. Die laufende Defang-Konfiguration wird **nicht** verändert.

**Nicht implementiert:** vollständige VAMIREO-Shell und Sys-Webadministration (inkl. austauschbarem Organisationslogo), lokale Benutzer/2FA, AD/Kerberos/OIDC, Rollen, E-Mail-Worker, automatisierte Löschung, Backup/Restore sowie produktive PMG-MIME-Integration und Abnahme. Bis dahin nur isolierte Tests mit fiktiven Links. Keine Nutzung durch Mitarbeitende.

## Dokumentation

- [Installation für Pilottest](docs/INSTALLATION.md)
- [Pflichtenheft](docs/PFLICHTENHEFT_VAMIREO_linkprotect.md)
- [Architektur](docs/ARCHITEKTUR.md)
- [Entwicklungsplan](docs/ENTWICKLUNGSPLAN.md)
- [Anforderungsmatrix](docs/ANFORDERUNGSMATRIX.md)
- [Testreport](docs/TESTREPORT.md)
- [VAMIREO.sys – verbindliche Anforderungen (einzige gültige Fassung)](https://github.com/tomi-w80/VAMIREO.sys/blob/main/TECHNISCHE_ANFORDERUNGEN_VAMIREO.md)

GPL-3.0-or-later. Siehe LICENSE. Kein fertiges Release.
