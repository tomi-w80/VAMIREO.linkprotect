# Anforderungsmatrix

Stand 28.12.2026 · Phase 0.1.0, kein Abnahmenachweis. Die Anforderungen selbst stehen ausschließlich in [VAMIREO.sys](https://github.com/tomi-w80/VAMIREO.sys/blob/main/TECHNISCHE_ANFORDERUNGEN_VAMIREO.md) (bei Projektstart Fassung 1.3, Blob e81d45b5ffa3be7b1eac20013cd24661c251bf10). Nicht explizit verifizierte Anforderungen gelten als offen. Vollständige Zuordnung zu konkreten Abnahmetests wird fortgeschrieben.

| TA-ID | Stand | Zielphase / Nachweis |
|---|---|---|
| TA-G01 | Teilweise – Compose-Entwurf; Docker-Lauf offen | 0.1–0.5 / TESTREPORT, ARCHITEKTUR |
| TA-G02 | Teilweise – keine externen Runtime-Dienste im Pilot; Abnahme offen | 0.1–0.5 / TESTREPORT, ARCHITEKTUR |
| TA-G03 | Umgesetzt im Entwurf – separates Repository und Stack | 0.1–0.5 / TESTREPORT, ARCHITEKTUR |
| TA-G04 | Teilweise – Compose-Projektname, Volumes, Port; Paralleltest offen | 0.1–0.5 / TESTREPORT, ARCHITEKTUR |
| TA-G05 | Teilweise – deutsche Portaltexte/Dokumentation; weitere Seiten offen | 0.1–0.5 / TESTREPORT, ARCHITEKTUR |
| TA-G06 | Teilweise – UTC-Zeitpunkte; deutsch-lokalisierte Sys-Anzeige offen | 0.1–0.5 / TESTREPORT, ARCHITEKTUR |
| TA-G07 | Teilweise – minimierte Daten und verschlüsselte URL, Benutzerrechte offen | 0.1–0.5 / TESTREPORT, ARCHITEKTUR |
| TA-G08 | Offen – axe in zwei simulierten Portalzuständen ohne Verstöße, vollständige Abnahme ausstehend | 0.1–0.5 / TESTREPORT, ARCHITEKTUR |
| TA-G09 | Teilweise – keine unfertigen Sys-Seiten freigeschaltet | 0.1–0.5 / TESTREPORT, ARCHITEKTUR |
| TA-G10 | Teilweise – Schlüsselumgebung, keine fest eingebauten Geheimnisse; Prüfung offen | 0.1–0.5 / TESTREPORT, ARCHITEKTUR |
| TA-G11 | Teilweise – GPL-3.0-or-later; Kompatibilitätsprüfung aller Pakete offen | 0.1–0.5 / TESTREPORT, ARCHITEKTUR |
| TA-B01 | Teilweise – Compose nur Proxy-Port; Laufzeittest offen | 0.1–0.5 / TESTREPORT, ARCHITEKTUR |
| TA-B02 | Offen; siehe verbindliche Vorgabe | 0.4–0.5 |
| TA-B03 | Teilweise – init-env.sh und .env.example; Installationsprüfung offen | 0.1–0.5 / TESTREPORT, ARCHITEKTUR |
| TA-B04 | Teilweise – Healthchecks; Containerstart offen | 0.1–0.5 / TESTREPORT, ARCHITEKTUR |
| TA-B05 | Offen; siehe verbindliche Vorgabe | 0.4–0.5 |
| TA-B06 | Offen; siehe verbindliche Vorgabe | 0.4–0.5 |
| TA-B07 | Offen; siehe verbindliche Vorgabe | 0.4–0.5 |
| TA-B08 | Offen; siehe verbindliche Vorgabe | 0.4–0.5 |
| TA-V01 | Teilweise – VERSION; Frontend-Build/Info noch abgleichen | 0.1–0.5 / TESTREPORT, ARCHITEKTUR |
| TA-V02 | Teilweise – CHANGELOG.md; weitere Pflege fortlaufend | 0.1–0.5 / TESTREPORT, ARCHITEKTUR |
| TA-V03 | Teilweise – Entwicklungszweig, PR-Entwurf geplant; kein Tag | 0.1–0.5 / TESTREPORT, ARCHITEKTUR |
| TA-V04 | Offen – CI muss grün sein | 0.1–0.5 / TESTREPORT, ARCHITEKTUR |
| TA-V05 | Offen – keine Produktionsfreigabe | 0.1–0.5 / TESTREPORT, ARCHITEKTUR |
| TA-K01 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-K02 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-K03 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-K04 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-K05 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-K06 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-N01 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-N02 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-N03 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-N04 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-N05 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-N06 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-F01 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-F02 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-F03 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-F04 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-Q01 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-Q02 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-Q03 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-Q04 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-D01 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-D02 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-D03 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-S01 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-S02 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-S03 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-O01 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-O02 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-O03 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-O04 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-O05 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-O06 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-A01 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-A02 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-A03 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-A04 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-A05 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-L01 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-L02 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-L03 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-L04 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-L05 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-L06 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-L07 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-L08 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-L09 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-P01 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-P02 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-P03 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-P04 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-P05 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-P06 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-P07 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-R01 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-R02 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-R03 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-R04 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-SSO01 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-SSO02 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-SSO03 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-SSO04 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-SSO05 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-SSO06 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-SSO07 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-SSO08 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-SSO09 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-SSO10 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-SSO11 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-SSO12 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-SSO13 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-SSO14 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-SSO15 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-SSO16 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-SSO17 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-SSO18 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-SSO19 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-SSO20 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-SSO21 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-SSO22 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-SSO23 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-SSO24 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-SSO25 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-SSO26 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-SSO27 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-I01 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-I02 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-M01 | Offen; siehe verbindliche Vorgabe | 0.3 |
| TA-M02 | Offen; siehe verbindliche Vorgabe | 0.3 |
| TA-M03 | Offen; siehe verbindliche Vorgabe | 0.3 |
| TA-M04 | Offen; siehe verbindliche Vorgabe | 0.3 |
| TA-M05 | Offen; siehe verbindliche Vorgabe | 0.3 |
| TA-M06 | Offen; siehe verbindliche Vorgabe | 0.3 |
| TA-M07 | Offen; siehe verbindliche Vorgabe | 0.3 |
| TA-M08 | Offen; siehe verbindliche Vorgabe | 0.3 |
| TA-M09 | Offen; siehe verbindliche Vorgabe | 0.3 |
| TA-M10 | Offen; siehe verbindliche Vorgabe | 0.3 |
| TA-SI01 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-SI02 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-C01 | Offen; siehe verbindliche Vorgabe | 0.3 |
| TA-C02 | Offen; siehe verbindliche Vorgabe | 0.3 |
| TA-C03 | Offen; siehe verbindliche Vorgabe | 0.3 |
| TA-H01 | Offen; siehe verbindliche Vorgabe | 0.3 |
| TA-H02 | Offen; siehe verbindliche Vorgabe | 0.3 |
| TA-H03 | Offen; siehe verbindliche Vorgabe | 0.3 |
| TA-H04 | Offen; siehe verbindliche Vorgabe | 0.3 |
| TA-H05 | Offen; siehe verbindliche Vorgabe | 0.3 |
| TA-H06 | Offen; siehe verbindliche Vorgabe | 0.3 |
| TA-H07 | Offen; siehe verbindliche Vorgabe | 0.3 |
| TA-H08 | Offen; siehe verbindliche Vorgabe | 0.3 |
| TA-H09 | Offen; siehe verbindliche Vorgabe | 0.3 |
| TA-W01 | Offen; siehe verbindliche Vorgabe | 0.3 |
| TA-W02 | Offen; siehe verbindliche Vorgabe | 0.3 |
| TA-W03 | Offen; siehe verbindliche Vorgabe | 0.3 |
| TA-W04 | Offen; siehe verbindliche Vorgabe | 0.3 |
| TA-W05 | Offen; siehe verbindliche Vorgabe | 0.3 |
| TA-W06 | Offen; siehe verbindliche Vorgabe | 0.3 |
| TA-W07 | Offen; siehe verbindliche Vorgabe | 0.3 |
| TA-BN01 | Offen; siehe verbindliche Vorgabe | 0.3 |
| TA-BN02 | Offen; siehe verbindliche Vorgabe | 0.3 |
| TA-BN03 | Offen; siehe verbindliche Vorgabe | 0.3 |
| TA-BN04 | Offen; siehe verbindliche Vorgabe | 0.3 |
| TA-X01 | Teilweise – nginx Header; Laufzeittest/ZAP offen | 0.1–0.5 / TESTREPORT, ARCHITEKTUR |
| TA-X02 | Offen; siehe verbindliche Vorgabe | 0.4–0.5 |
| TA-X03 | Offen; siehe verbindliche Vorgabe | 0.4–0.5 |
| TA-X04 | Teilweise – Audit-Ereignisse; Unveränderlichkeit und Aufbewahrung offen | 0.1–0.5 / TESTREPORT, ARCHITEKTUR |
| TA-X05 | Offen – Zugriffslogs deaktiviert, strukturierte technische Logs/Anfragekennung fehlen | 0.1–0.5 / TESTREPORT, ARCHITEKTUR |
| TA-X06 | Offen; siehe verbindliche Vorgabe | 0.4–0.5 |
| TA-X07 | Offen; siehe verbindliche Vorgabe | 0.4–0.5 |
| TA-T01 | Teilweise – CI-Entwurf; Lint/Typentests Backend, CI-Ergebnisse offen | 0.1–0.5 / TESTREPORT, ARCHITEKTUR |
| TA-T02 | Offen – umfangreiche Grundausstattungstests folgen | 0.1–0.5 / TESTREPORT, ARCHITEKTUR |
| TA-T03 | Teilweise – Testreport dokumentiert Grenzen | 0.1–0.5 / TESTREPORT, ARCHITEKTUR |
| TA-Z01 | Offen – wiederverwendbare recruiting-Shell und Sys/Auth in Phase 2 integrieren | 0.1–0.5 / TESTREPORT, ARCHITEKTUR |
| TA-OE-01 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-OE-02 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-OE-03 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-OE-04 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-OE-05 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-OE-06 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-OE-07 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-OE-08 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-OE-09 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-OE-10 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-OE-11 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-OE-12 | Offen; siehe verbindliche Vorgabe | 0.2 |

## Fachanforderungen

| ID | Stand | Nachweis |
|---|---|---|
| LP-01 | Teilweise: isolierte Registrierung; MIME-Integration offen | pmg/, Test PMG offen |
| LP-02 | Teilweise: Portal, Status/Abbruch | Vitest, Playwright (simulierte API), axe |
| LP-03 | Teilweise: Anträge und CLI; Benutzer/Rechte offen | test_flow |
| LP-04 | Teilweise: exakte Domainregeln, HTTPS, Deny vor Allow | test_policy_deny_overrides, test_flow, test_tampering_expiry_and_exact_domain |
| LP-05 | Teilweise: keine Live-Fetches/Cloud; Datenquellen offen | Architektur |
| LP-06 | Teilweise: Signatur, TTL, URL-Verschlüsselung | test_url_and_signature, test_flow, test_tampering_expiry_and_exact_domain |
| LP-07 | Offen | Phase 0.2/0.3 |
| LP-08 | Teilweise: geliefertes Original-Logo, Sys-Upload offen | assets/branding/logo.webp, Phase 0.2 |
| LP-09 | Offen | Phase 0.3 |
| LP-10 | Teilweise: Compose-Entwurf und PMG-Testadapter | Testreport |
| LP-11 | Offen | Phase 0.2 |
| LP-12 | Teilweise: minimaler Datensatz/Audit-Events | test_flow, Architektur; Löschkonzept offen |
