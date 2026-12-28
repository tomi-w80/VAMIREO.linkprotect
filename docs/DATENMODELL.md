# Datenmodell – Phase 1

- `links`: opake zufällige Kennung, verschlüsselte Original-URL, Domain, Scheme, Zustand (new/requested/approved/denied), UTC-Erstellung, Ablauf, Anzahl Freigaben.
- `domain_rules`: normalisierte Domain als PK, allow/deny; keine Subdomain-Wildcards, Blacklist und Einzelsperre vor Freigabe.
- `audit`: Ereignis, Objektkennung bzw. Domain, UTC-Zeitpunkt. Kein Token oder Originalziel.
- Migration 0001 über Alembic. Benutzer, Rollen, Sitzungen, Organisation, Benachrichtigungen, konkrete Prüfer und unveränderbares Audit folgen als eigene Migrationen.
