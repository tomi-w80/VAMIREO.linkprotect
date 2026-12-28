# Changelog

## [0.1.0] – 2026-12-28 (Entwicklungsstand)

### Hinzugefügt
- Warnportal mit VAMIREO.linkprotect-Logo und responsiver Darstellung.
- Gateway-Registrierung, signierte Linkreferenzen, verschlüsselte URL-Speicherung, Freigabeanfrage und lokale Pilotverwaltung.
- Compose-Entwurf, Migrationen, Unit-/API- und Browser-Tests, CI und Perl-Testadapter.

### Behoben
- CI-Runner auf Ubuntu 24.04 festgelegt; Trivy-Action auf verifizierten Release-Tag korrigiert.

### Sicherheit
- Vite und Vitest auf gepatchte Versionen angehoben; npm audit meldet lokal 0 bekannte Schwachstellen.
- Standardmäßig keine Weiterleitung. Sperren haben Vorrang. Nur HTTPS-Ziele können explizit geöffnet werden.
- Keine serverseitigen Aufrufe der Zielwebseiten, keine externen Prüfdienste.

### Dokumentation
- Pflichtenheft, Anforderungsmatrix, Entwicklungsplan, Architektur und Pilot-Testreport.
- Offene Anforderungen: vollständige Sys-Administrationsoberfläche, Authentifizierung, produktive PMG-Anbindung und alle Abnahmetests.
