# Rollen und Rechte

Phase 1: keine Webadministration. Der Gateway-Schlüssel erlaubt nur Registrierung. Ein gültiger Linktoken erlaubt Status, idempotenten Prüfantrag und die explizite Auflösung **nur** dieses Links nach Freigabe. Container-CLI ist auf den privilegierten Testoperator begrenzt, kein produktives Rollenmodell.

Ziel: Mitarbeiter können zugeordneten Link prüfen/anfragen; fachliche Linkprüfer verwalten Freigaben, Regeln und Fachprotokolle; lokale Sys-Administratoren mit verpflichtender 2FA verwalten Benutzer, Rollen, Organisation und Anbindungen, ohne fachliche Berechtigungen. Keine Selbstzuweisung fachlicher Rollen. AD-Konten keine Sys-Rechte. Rechte und Geltungsbereich serverseitig.
