# Rollen und Rechte – Phase 2 (Teilausbau)

- Gateway-Schlüssel: ausschließlich Registrierung.
- Linktoken: Status, idempotenter Prüfantrag und explizite Auflösung nur dieses Links nach Freigabe und vor Ablauf; kein Benutzer-Login.
- Lokales Konto ohne Rechte: keine fachlichen oder Sys-Berechtigungen.
- Systemadministration: Benutzerverwaltung, Organisation, Logo, Sys-Audit. **Keine fachlichen Linkprüfrechte.**
- Linkprüfung: fachliche Linkliste, entschärfte Zielprüfung und Einzelfallentscheidung; keine Sys-Rechte.
- Host-CLI: privilegierter Testoperator, außerhalb des Webrollenmodells.

Neue lokale Konten erhalten keine Rechte. Rechte werden serverseitig kontrolliert, Änderungen widerrufen Sessions; eigene Rolle und Deaktivierung sind gesperrt. Alle lokalen Konten erfordern TOTP und einen initialen Passwortwechsel.

Feste exklusive Rollen sind eine Pilotentscheidung, keine vollständige TA-Implementierung. Produktive AD-/Kerberos-Abnahme, OIDC, frei definierbare Rollen/Rechtegruppen und Objektberechtigung für Mitarbeitende bleiben offen.

AD-Konten werden über objectGUID zugeordnet, besitzen beim Erstlogin keine Rechte und können nur eine fachliche Rolle erhalten. Ein ausdrücklich importiertes Konto kann die fachliche Rolle eines ausgewählten Benutzers kopieren; niemals Sys. Lokale Nicht-Sys-Konten können ausdrücklich auf AD umgestellt werden (dabei werden bisherige lokale Anmeldedaten, MFA, Sitzungen und Rechte entfernt). Kein automatischer Fallback lokaler Konten auf AD.
