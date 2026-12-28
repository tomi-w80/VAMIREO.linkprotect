# VAMIREO.linkprotect

**Entwicklungsstand 0.4.5, nicht produktionsbereit.**

Selbst gehosteter Schutz für Links in E-Mails von außen. Ein Klick führt zuerst auf ein eigenes Portal. Es zeigt die entschärfte Ziel-Domain und öffnet das Ziel nur, wenn die IT es freigegeben hat. Unbekannte Links bleiben gesperrt. Es gibt keine externen Prüfdienste, und die Anwendung ruft Zielseiten nie selbst auf.

## Was funktioniert

- **Portal:** Status, Prüfung anfordern, bewusstes Öffnen nach Freigabe
- **Linkprüfung:** Übersicht, Links, befristete Freigaben, Domain-Regeln mit Import von Sperrlisten, Statistik, Protokoll
- **Mitarbeitende:** eigene Anfragen, Benachrichtigung über die Entscheidung
- **Mail-Gateway:** Erweiterung für die Defang-Aktion im Proxmox Mail Gateway, die Links durch Portaladressen ersetzt und bei jedem Fehler entschärft
- **Administration:** Benutzer, eigene Rollen, Organisation mit Logo, Active Directory, Windows-Anmeldung, E-Mail-Versand, Einstellungen, Audit-Protokoll
- **Betrieb:** Skripte für Installation, Update, verschlüsseltes Backup, Wiederherstellung und Deinstallation

## Was noch fehlt

- **Pilotbetrieb der Gateway-Erweiterung auf einem echten Proxmox Mail Gateway.** Geprüft ist sie bisher mit dessen Quellcode, nicht auf einem laufenden System.
- Gemeinsame Anmeldung über den zentralen VAMIREO-Anmeldedienst
- Abnahme im echten Active Directory, auf Terminalservern und mobilen Geräten, Sicherheitsscan mit OWASP ZAP

Der genaue Stand steht in [Anforderungsmatrix](docs/ANFORDERUNGSMATRIX.md) und [Testreport](docs/TESTREPORT.md).

## Schnellstart

Voraussetzungen und HTTPS-Proxy beschreibt die [Installationsanleitung](docs/INSTALLATION.md).

```sh
sh scripts/install.sh https://linkprotect.example.org
```

## Dokumentation

- Bedienung: [Benutzerhandbuch](docs/BENUTZERHANDBUCH.md), [Administrationshandbuch](docs/ADMINISTRATION.md), [Installation](docs/INSTALLATION.md)
- Fachlich: [Pflichtenheft](docs/PFLICHTENHEFT_VAMIREO_linkprotect.md), [Rollen und Rechte](docs/ROLLEN_RECHTE.md), [Datenschutz](docs/DATENSCHUTZ.md)
- Technisch: [Architektur](docs/ARCHITEKTUR.md), [Datenmodell](docs/DATENMODELL.md), [Testplan](docs/TESTPLAN.md)
- Planung: [Entwicklungsplan](docs/ENTWICKLUNGSPLAN.md), [Offene Entscheidungen](docs/OFFENE_ENTSCHEIDUNGEN.md), [Changelog](CHANGELOG.md)
- Verbindliche technische Vorgaben: [VAMIREO.sys](https://github.com/tomi-w80/VAMIREO.sys/blob/main/TECHNISCHE_ANFORDERUNGEN_VAMIREO.md)

Lizenz: GPL-3.0-or-later, siehe [LICENSE](LICENSE).
