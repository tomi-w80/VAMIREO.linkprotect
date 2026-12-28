# Architektur

Status 0.1.0, Pilot. Referenzen: VAMIREO.sys (TA, Fassung 1.3), VAMIREO.recruiting (Grundausstattung). Der Referenzaufbau wurde geprüft; das öffentliche Warnportal ist fachlich neu. In Phase 2 werden die wiederverwendbaren Shell-, Sys-, Auth- und Anbindungsbausteine aus recruiting auf Abhängigkeiten geprüft und übernommen (TA-Z01). Aktuell keine neue Sys-Weboberfläche oder Login-Funktion.

## Datenfluss

PMG → TLS-Registrierung mit eigenem Gateway-Schlüssel → Backend validiert URL und verschlüsselt Ziel mit Fernet → PostgreSQL → opake ID + HMAC-SHA256-Signatur → URL mit Token im Fragment (`/link#token=…`). Fragment erscheint nicht in HTTP-Zugriffslogs. Portal sendet Token ausschließlich in JSON-POST an eigene API. Backend prüft Signatur und TTL, gibt Domain entschärft und Status zurück. Die Webansicht lädt keine Zielinhalte. Freigabe wird bei Klick erneut serverseitig ermittelt; Blacklist/Einzelsperre hat Vorrang. Ausschließlich HTTPS, explizite Bestätigung. Nicht unterstützte Registrierung muss auf dem Gateway defangt werden.

## Sicherheitsgrenzen

- Token ist ein zeitlich begrenzter Bearer-Berechtigungsnachweis für **genau einen Link**, kein Benutzer-Login. Weitergegebene Mail erlaubt einem Dritten denselben Zugriff. Für den Produktivbetrieb sind Authentifizierung, Objektberechtigung und Missbrauchsschutz nach TA nachzurüsten.
- URL-Parser lehnt Nicht-HTTP(S), Zugangsdaten, IP-Literale, Sonderports, Backslashes, nicht-ASCII und erkennbare lokale Hostnamen ab. ASCII-Punycode möglich; keine Behauptung, dass ein Domainname öffentlich/routbar ist.
- Kein serverseitiger Netzwerkabruf der Ziele; daher keine SSRF durch einen URL-Scanner in diesem Stand. Browserweiterleitungen können dennoch auf geänderte DNS-Ziele oder offene Redirects folgen; keine Sicherheitsgarantie. Whitelist nur für sehr sorgfältig geprüfte exakte Domains.
- Zugriff auf verschlüsselte URL-Pfade nur über privilegierte Pilot-CLI bzw. explizite Freigabe. Domain bleibt als Index im Klartext. Kein Mailinhalt/Absender/Empfänger erfasst. Token und PII nicht loggen; externe Proxys entsprechend konfigurieren.
- Datenbank und Backend nicht öffentlich gemappt; nur nginx, standardmäßig Loopback. Kein Egress-Netz für Backend. TLS am vorhandenen Reverse-Proxy. Noch kein unabhängiger ZAP- oder Penetrationstest.
- Audit ist in Phase 1 nur ereignisorientiert, noch keine DB-erzwungene Unveränderlichkeit, personenbezogene Rollen oder vollständig konfigurierte Löschfristen.
- Kein produktiver Einsatz ohne geklärte Backup-/Schlüsselrotation, Datenaufbewahrung und Rechteprüfung, Rate-Limits, PMG-Test.

## Technik

Python 3.12, FastAPI, Pydantic 2, SQLAlchemy 2, Alembic, PostgreSQL 17, React 19, Vite, TypeScript, TanStack Query, nginx. Tests pytest, Vitest, Playwright/axe. Redis/Celery/ClamAV erst mit Benachrichtigungs- und Upload-Funktionen; keine nicht genutzten Container in Phase 1. Vollständige Paket-/Image-Digest-Pins und Updateprozess vor Produktionsfreigabe. Die öffentliche Portalseite hat einen dunkeltürkisen Akzent (#00646b). Navigationsfarbe der künftigen Shell separat abstimmen, da recruiting bereits Petrol nutzt. Kein Sys-Farbwähler vorgesehen (TA-F01).
