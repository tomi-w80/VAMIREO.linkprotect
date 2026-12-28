# Testplan

Phase 1: URL-Parser (Schemata, IP, Userinfo, Sonderport, eingebettete Zeichen), Tokenmanipulation, Ablauf, Key-Prüfung, keine Klartext-URL im Status, Freigabe-/Sperrpriorität, exakte Domain, idempotenter Antrag, No-Store. API-Tests lokal mit SQLite und CI mit separatem PostgreSQL. Migration Upgrade/Downgrade in CI. React-Build, Vitest, Playwright mit simulierten API-Antworten, axe hell/dunkel/mobile. Perl-Syntax und Testadapter; produktiver PMG-Test offen. CI-Image-Build und Trivy vor Release.

Vor Produktion: vollständige TA-Abnahmeliste, echtes AD/Kerberos, OIDC, 2FA, Rechte- und CSRF-Tests, Upload/ClamAV, SMTP-Test, Sicherheitsprüfung einschließlich OWASP ZAP und DNS-/Redirect-Risiken, MIME-Fallback-Test auf PMG 9.1, Wiederherstellungszeit, PWA-Gerätetests. Keine ungetestete Funktion als bestanden markieren.
