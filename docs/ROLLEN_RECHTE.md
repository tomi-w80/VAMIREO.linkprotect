# Rollen und Rechte – Phase 2 (Teilausbau)

- Gateway-Schlüssel: ausschließlich Registrierung.
- Linktoken: Status, idempotenter Prüfantrag und explizite Auflösung nur dieses Links nach Freigabe und vor Ablauf; kein Benutzer-Login.
- Lokales Konto ohne Rechte: keine fachlichen oder Sys-Berechtigungen.
- Systemadministration: Benutzerverwaltung, Organisation, Logo, Sys-Audit. **Keine fachlichen Linkprüfrechte.**
- Linkprüfung: fachliche Linkliste, entschärfte Zielprüfung und Einzelfallentscheidung; keine Sys-Rechte.
- Host-CLI: privilegierter Testoperator, außerhalb des Webrollenmodells.

Neue lokale Konten erhalten keine Rechte. Rechte werden serverseitig kontrolliert, Änderungen widerrufen Sessions; eigene Rolle und Deaktivierung sind gesperrt. Alle lokalen Konten erfordern TOTP und einen initialen Passwortwechsel.

Feste exklusive Rollen sind eine Pilotentscheidung, keine vollständige TA-Implementierung. AD/Kerberos/OIDC, frei definierbare Rollen/Rechtegruppen und Objektberechtigung für Mitarbeitende bleiben offen.
