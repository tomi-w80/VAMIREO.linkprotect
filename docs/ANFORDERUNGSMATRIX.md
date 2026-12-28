# Anforderungsmatrix

Stand 28.12.2026 · Phase 0.2.0 (Teilausbau), kein Abnahmenachweis. Die Anforderungen selbst stehen ausschließlich in [VAMIREO.sys](https://github.com/tomi-w80/VAMIREO.sys/blob/main/TECHNISCHE_ANFORDERUNGEN_VAMIREO.md) (bei Projektstart Fassung 1.3, Blob e81d45b5ffa3be7b1eac20013cd24661c251bf10). Nicht explizit verifizierte Anforderungen gelten als offen. Vollständige Zuordnung zu konkreten Abnahmetests wird fortgeschrieben.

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
| TA-V03 | Teilweise – 0.1.0 gemergt; 0.2.0 Entwicklungszweig | 0.1–0.5 / TESTREPORT, ARCHITEKTUR |
| TA-V04 | Teilweise – 0.1.0 CI grün, 0.2.0 separat prüfen | 0.1–0.5 / TESTREPORT, ARCHITEKTUR |
| TA-V05 | Offen – keine Produktionsfreigabe | 0.1–0.5 / TESTREPORT, ARCHITEKTUR |
| TA-K01 | Teilweise – Logo, Startseite, Name und Organisationsname | 0.2 / TESTREPORT, ARCHITEKTUR |
| TA-K02 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-K03 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-K04 | Teilweise – Darstellung und Passwort; übrige Einstellungen offen | 0.2 / TESTREPORT, ARCHITEKTUR |
| TA-K05 | Teilweise – Initialen, Profilmenü, Abmelden; Bild offen | 0.2 / TESTREPORT, ARCHITEKTUR |
| TA-K06 | Teilweise – dunkel-neutrale Kopfzeile | 0.2 / TESTREPORT, ARCHITEKTUR |
| TA-N01 | Teilweise – getrennte Navigation, feste exklusive Rollen | 0.2 / TESTREPORT, ARCHITEKTUR |
| TA-N02 | Teilweise – Gruppen und Aufklappbarkeit | 0.2 / TESTREPORT, ARCHITEKTUR |
| TA-N03 | Teilweise – rollenabhängige Navigation | 0.2 / TESTREPORT, ARCHITEKTUR |
| TA-N04 | Teilweise – einklappbar und mobile Schublade | 0.2 / TESTREPORT, ARCHITEKTUR |
| TA-N05 | Teilweise – Tastatur/aria-current, Browser-Axe-Auszüge | 0.2 / TESTREPORT, ARCHITEKTUR |
| TA-N06 | Teilweise – zentrale Gruppen-Konfiguration in workspace.tsx; vollständiger Rechte-Test offen | 0.2 / TESTREPORT, ARCHITEKTUR |
| TA-F01 | Teilweise – eigenständige dunkelviolette Navigation | 0.2 / TESTREPORT, ARCHITEKTUR |
| TA-F02 | Teilweise – axe in geprüften Zuständen; vollständiger Nachweis offen | 0.2 / TESTREPORT, ARCHITEKTUR |
| TA-F03 | Teilweise – Tokens eingeführt, Restfarben offen | 0.2 / TESTREPORT, ARCHITEKTUR |
| TA-F04 | Teilweise – Farbe in ARCHITEKTUR | 0.2 / TESTREPORT, ARCHITEKTUR |
| TA-Q01 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-Q02 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-Q03 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-Q04 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-D01 | Teilweise – drei Modi; Initialisierung vor Zeichnen noch prüfen | 0.2 / TESTREPORT, ARCHITEKTUR |
| TA-D02 | Teilweise – 360px-Browsertest grün; vollständige Abnahme offen | 0.2 / TESTREPORT, ARCHITEKTUR |
| TA-D03 | Teilweise – Systemfonts | 0.2 / TESTREPORT, ARCHITEKTUR |
| TA-S01 | Teilweise – Info für alle Rollen; Umfang prüfen | 0.2 / TESTREPORT, ARCHITEKTUR |
| TA-S02 | Teilweise – serverseitige feste Rollen; granulare Rechte offen | 0.2 / TESTREPORT, ARCHITEKTUR |
| TA-S03 | Teilweise – Audit-Ereignisse mit Actor, vorher/nachher offen | 0.2 / TESTREPORT, ARCHITEKTUR |
| TA-O01 | Teilweise – Organisationsstammdaten; E-Mail/PDF offen | 0.2 / TESTREPORT, ARCHITEKTUR |
| TA-O02 | Teilweise – Logo, Vorschau, Reset, Typ/Größe, Scan; echter ClamAV-Test offen | 0.2 / TESTREPORT, ARCHITEKTUR |
| TA-O03 | Teilweise – Kopfzeile/Anmeldung/Warnportal; PDF/E-Mail offen | 0.2 / TESTREPORT, ARCHITEKTUR |
| TA-O04 | Teilweise – SVG serverseitig abgelehnt | 0.2 / TESTREPORT, ARCHITEKTUR |
| TA-O05 | Teilweise – originales Produktlogo, Software-Info; vollständig prüfen | 0.2 / TESTREPORT, ARCHITEKTUR |
| TA-O06 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-A01 | Teilweise – lokale und AD-Konten; echtes AD noch abzunehmen | 0.2 / TESTREPORT, ARCHITEKTUR |
| TA-A02 | Teilweise – gemeinsames Anmeldeformular und kein Fallback lokaler Konten; SSO offen | 0.2 / TESTREPORT, ARCHITEKTUR |
| TA-A03 | Teilweise – neue Konten ohne Rechte, explizite fachliche Rollenkopie | 0.2 / TESTREPORT, ARCHITEKTUR |
| TA-A04 | Teilweise – exklusive Sys-/Fachrollen, Selbständerung gesperrt | 0.2 / TESTREPORT, ARCHITEKTUR |
| TA-A05 | Teilweise – ausdrücklich bestätigte AD-Umstellung, keine stille Übernahme | 0.2 / TESTREPORT, ARCHITEKTUR |
| TA-L01 | Teilweise – AD-Anbindung implementiert; echter AD-Abnahmetest offen | 0.2 / TESTREPORT, ARCHITEKTUR |
| TA-L02 | Teilweise – LDAPS/STARTTLS, Pflichtprüfung, eigene CA; lokale TLS-Negativtests grün | 0.2 / TESTREPORT, ARCHITEKTUR |
| TA-L03 | Teilweise – ausschließlich read-only LDAP und verschlüsseltes Bind-Passwort; Dienstkonto durch Betreiber | 0.2 / TESTREPORT, ARCHITEKTUR |
| TA-L04 | Teilweise – eine Gruppe, nested membership geprüft; Samba-CI folgt | 0.2 / TESTREPORT, ARCHITEKTUR |
| TA-L05 | Teilweise – persistente eindeutige objectGUID und Namenskollisionstest | 0.2 / TESTREPORT, ARCHITEKTUR |
| TA-L06 | Teilweise – Erstlogin ohne Rechte, Einzelimport und explizite Fachrollenkopie | 0.2 / TESTREPORT, ARCHITEKTUR |
| TA-L07 | Teilweise – 15-Minuten-Revalidierung, 60s Poll ohne Idle-Verlängerung, Sperrtests simuliert | 0.2 / TESTREPORT, ARCHITEKTUR |
| TA-L08 | Teilweise – lokale Konten unabhängig von AD, Ausfallsimulation grün | 0.2 / TESTREPORT, ARCHITEKTUR |
| TA-L09 | Teilweise – Verbindungstest mit sicheren Fehlermeldungen, echte AD-Abnahme offen | 0.2 / TESTREPORT, ARCHITEKTUR |
| TA-P01 | Teilweise – lokale Sys-Konten mit 2FA, AD-Sys-Rolle serverseitig gesperrt | 0.2 / TESTREPORT, ARCHITEKTUR |
| TA-P02 | Teilweise – TOTP, zehn Einmal-Recoverycodes, Replay-Test | 0.2 / TESTREPORT, ARCHITEKTUR |
| TA-P03 | Teilweise – lokale MFA zwingend, Login-Stufen geprüft | 0.2 / TESTREPORT, ARCHITEKTUR |
| TA-P04 | Teilweise – Bootstrap-Skript und erzwungene MFA/Passwortwechsel | 0.2 / TESTREPORT, ARCHITEKTUR |
| TA-P05 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-P06 | Teilweise – Argon2id und Liste häufiger Passwörter | 0.2 / TESTREPORT, ARCHITEKTUR |
| TA-P07 | Offen; siehe verbindliche Vorgabe | 0.2 |
| TA-R01 | Teilweise – sichere Cookies, CSRF, 30 Minuten Idle; Konfigurierbarkeit offen | 0.2 / TESTREPORT, ARCHITEKTUR |
| TA-R02 | Teilweise – konto- und adressbezogener DB-Limiter, Proxy-Konfiguration offen | 0.2 / TESTREPORT, ARCHITEKTUR |
| TA-R03 | Teilweise – serverseitige Rechteprüfung und API-Tests; objektbezogene Rechte offen | 0.2 / TESTREPORT, ARCHITEKTUR |
| TA-R04 | Teilweise – Login, MFA, Logout, Rollenereignisse | 0.2 / TESTREPORT, ARCHITEKTUR |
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
| TA-SSO19 | Teilausbau: SPNEGO/Kerberos, Docker-Secret; KDC-Test/Abnahme prüfen | 0.2 |
| TA-SSO20 | Teilausbau: AES-Keytab und MIT-AES-Profil, NTLM-Ablehnung | 0.2 |
| TA-SSO21 | Teilausbau: AD-Zugangsgruppe, Kontoanlage ohne Rechte, Sitzungsnachprüfung | 0.2 |
| TA-SSO22 | Teilausbau: DB-Hash-Replay-Sperre plus Kerberos-Bibliothek | 0.2 |
| TA-SSO23 | Teilausbau: Keine Sys-Rechte; lokaler 2FA-Fallback | 0.2 |
| TA-SSO24 | Teilausbau: Sys-Konfiguration und Keytab-Metadaten | 0.2 |
| TA-SSO25 | Teilausbau: Optionaler Autologin, Abmelde-Unterdrückung und manueller Login | 0.2 |
| TA-SSO26 | Teilausbau: Origin und eigener Header, Rate-Limits, getrennte Audit-Ereignisse | 0.2 |
| TA-SSO27 | Teilausbau: Browser-GPO im Administrationshandbuch; echte Client-Abnahme offen | 0.2 |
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
| TA-Z01 | Teilweise – Icon, Disclosure, Tokens und Passwortlogik aus recruiting übernommen, weitere Vorlage offen | 0.2 / TESTREPORT, ARCHITEKTUR |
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


## Phase 2 – ergänzender Nachweis, keine vollständige TA-Abnahme

Die weiterhin als offen markierten Einzelanforderungen wurden noch nicht abschließend gegen die zentrale Vorgabe geprüft. Lokale Anmeldung, TOTP und Wiederherstellungscodes, feste Rollen, Sys-Benutzer/Organisation/Audit, Logo, Teile der Shell und Info/Handbuch sind jetzt im Teilausbau implementiert (siehe TESTREPORT). AD/Kerberos/OIDC, SMTP, dynamische Rechte, vollständige Sys-Seiten und alle produktiven Integrations-/Abnahmetests bleiben offen. Keine vollständige TA-Konformitätsbehauptung.

LDAP-Nachtrag: siehe TESTREPORT und INSTALLATION. AD-Client aus der Vorlage übernommen. OIDC, vollständige Sys- und Fachrechte sowie produktive AD-Abnahme bleiben offen.

Windows-Nachtrag: TA-SSO19–27 im Teilausbau; keine Abnahme im produktiven AD oder Terminalserver.
