# Architektur

Status 0.2.0, Teilausbau. Referenzen: VAMIREO.sys (TA, Fassung 1.3), VAMIREO.recruiting (Grundausstattung). Der Referenzaufbau wurde geprüft; das öffentliche Warnportal ist fachlich neu. In Phase 2 wurden Icon, Disclosure, Design-Tokens und Passwortlogik aus VAMIREO.recruiting übernommen und angepasst; das Sitzungsmodell orientiert sich am Referenzprojekt (TA-Z01). Lokale Sys- und Reviewer-Oberflächen sind vorhanden. AD-Client aus recruiting übernommen, weitere Anbindungen und volle TA-Abdeckung folgen.

## Datenfluss

PMG → TLS-Registrierung mit eigenem Gateway-Schlüssel → Backend validiert URL und verschlüsselt Ziel mit Fernet → PostgreSQL → opake ID + HMAC-SHA256-Signatur → URL mit Token im Fragment (`/link#token=…`). Fragment erscheint nicht in HTTP-Zugriffslogs. Portal sendet Token ausschließlich in JSON-POST an eigene API. Backend prüft Signatur und TTL, gibt Domain entschärft und Status zurück. Die Webansicht lädt keine Zielinhalte. Freigabe wird bei Klick erneut serverseitig ermittelt; Blacklist/Einzelsperre hat Vorrang. Ausschließlich HTTPS, explizite Bestätigung. Nicht unterstützte Registrierung muss auf dem Gateway defangt werden.

## Sicherheitsgrenzen

- Token ist ein zeitlich begrenzter Bearer-Berechtigungsnachweis für **genau einen Link**, kein Benutzer-Login. Weitergegebene Mail erlaubt einem Dritten denselben Zugriff. Für den Produktivbetrieb sind Authentifizierung, Objektberechtigung und Missbrauchsschutz nach TA nachzurüsten.
- URL-Parser lehnt Nicht-HTTP(S), Zugangsdaten, IP-Literale, Sonderports, Backslashes, nicht-ASCII und erkennbare lokale Hostnamen ab. ASCII-Punycode möglich; keine Behauptung, dass ein Domainname öffentlich/routbar ist.
- Kein serverseitiger Netzwerkabruf der Ziele; daher keine SSRF durch einen URL-Scanner in diesem Stand. Browserweiterleitungen können dennoch auf geänderte DNS-Ziele oder offene Redirects folgen; keine Sicherheitsgarantie. Whitelist nur für sehr sorgfältig geprüfte exakte Domains.
- Zugriff auf verschlüsselte URL-Pfade nur über privilegierte Pilot-CLI, entschärft über die Reviewer-Oberfläche bzw. explizite Freigabe. Domain bleibt als Index im Klartext. Kein Mailinhalt/Absender/Empfänger erfasst. Token und PII nicht loggen; externe Proxys entsprechend konfigurieren.
- Datenbank und Backend nicht öffentlich gemappt; nur nginx, standardmäßig Loopback. Standardmäßig kein Egress-Netz für Backend. Optionales AD-Overlay mit gezielter Firewall-Freigabe am Host. TLS am vorhandenen Reverse-Proxy. Noch kein unabhängiger ZAP- oder Penetrationstest.
- Audit bleibt in Phase 2 ereignisorientiert, noch keine DB-erzwungene Unveränderlichkeit, personenbezogene Rollen oder vollständig konfigurierte Löschfristen.
- Kein produktiver Einsatz ohne geklärte Backup-/Schlüsselrotation, Datenaufbewahrung und Rechteprüfung, Rate-Limits, PMG-Test.

## Technik

Python 3.12, FastAPI, Pydantic 2, SQLAlchemy 2, Alembic, PostgreSQL 17, React 19, Vite, TypeScript, TanStack Query, nginx. Tests pytest, Vitest, Playwright/axe. ClamAV zur zwingenden Logo-Prüfung über internes Netz, separates Update-Netz. Redis/Celery erst mit Benachrichtigungsfunktionen. Vollständige Paket-/Image-Digest-Pins und Updateprozess vor Produktionsfreigabe. Die öffentliche Portalseite hat einen dunkeltürkisen Akzent (#00646b). Die linke Navigation nutzt als vorläufig eigenständige Farbe Dunkelviolett (#51416f; Weiß-Kontrast 8,99:1), getrennt von Petrol (recruiting) und Lebenshilfe-Blau. Die Akzentfarbe des öffentlichen Portals bleibt Dunkeltürkis (#00646b). Kein Sys-Farbwähler vorgesehen (TA-F01).

## Sys-Anmeldung und Logo

Argon2id, MFA-Enrollment mit verschlüsseltem TOTP-Geheimnis, einmalige gehashte Recovery-Codes, Replay-Schutz, serverseitige Sitzungen mit Secure/HttpOnly/SameSite-Strict-Cookie, CSRF- und Origin-Prüfung. Getrennte Voranmeldestufen verleihen keine Fach-/Sys-Rechte. Datenbankbasierte Rate-Limits; nginx-Eingangslimits sind zusätzlich aktiv. Lokale Konten und AD-Konten in diesem Teilausbau, ausschließlich lokale Sys-Rechte. Logo wird via ClamAV INSTREAM vor der serverseitigen Bilddekodierung gescannt; bei Scannerfehler keine Speicherung. Rollen sind fest und exklusiv. Security-Review und echte Integrationstests sind noch erforderlich.


## AD-Anbindung (Teilausbau)

Übernommener Directory-Client aus VAMIREO.recruiting mit zusätzlichen fail-closed Prüfschritten, deaktivierten LDAP-Referrals und festem AD-Schema. Ausschließlich LDAPS 636 oder STARTTLS 389; Zertifikats- und Hostnamenprüfung zwingend, optional eigene CA. Keine unverschlüsselten Bind-Operationen. Genau ein Gruppen-DN, verschachtelte Mitgliedschaften über AD-Matching-Rule. Identität per objectGUID, Namenskollisionen werden abgewiesen; lokale Konten haben niemals automatischen AD-Fallback. Das Dienstkonto hat nur die vom Betreiber eingerichteten Leserechte. AD-Benutzerpasswörter werden nicht gespeichert. Lokale Administration hat auch bei AD-Ausfall Zugriff. Abgleich nach 15 Minuten beim nächsten geschützten Request, Browser-Poll 60 Sekunden (verlängert Idle nicht); auf fehlgeschlagene Prüfung folgt Sitzungswiderruf. Konfigurationsrevisionen entziehen AD-Sitzungen den Zugriff. Optionaler Egress nur bei bewusstem Compose-Overlay; Firewall-Einschränkung am Host Voraussetzung. Echte AD-Abnahme und OIDC-Ausbau stehen aus. Test-Samba-Container ausschließlich für CI, keine produktiven Zugangsdaten.

## Windows-Anmeldung

Separater expliziter SPNEGO-Endpunkt, Ursprung und eigener Login-Header erforderlich. GSSAPI akzeptiert ausschließlich vollständige Kerberos-Kontexte für den erwarteten HTTP-SPN; AES-only Keytab sowie MIT-Konfiguration. Der Token wird atomar als SHA-256-Digest für 24 Stunden registriert, zusätzlich zum MIT-Replay-Cache. Erst danach AD-Kontostatus, Gruppenmitgliedschaft und objectGUID wie bei LDAP prüfen. Windows-Sitzungen tragen die LDAP- und Kerberos-Konfigurationsrevision. Die Keytab kommt ausschließlich aus einem read-only Docker-Secret. Keine neue ausgehende Zielabfrage. Keine Kerberos-Delegation an nachgelagerte Dienste.
