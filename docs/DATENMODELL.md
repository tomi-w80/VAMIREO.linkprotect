# Datenmodell – Phase 2

- `links`: opake zufällige Kennung, verschlüsselte Original-URL, Domain, Scheme, Zustand (new/requested/approved/denied), UTC-Erstellung, Ablauf, Anzahl Freigaben.
- `domain_rules`: normalisierte Domain als PK, allow/deny; keine Subdomain-Wildcards, Blacklist und Einzelsperre vor Freigabe.
- `audit`: Ereignis, Objektkennung bzw. Domain, UTC-Zeitpunkt. Kein Token oder Originalziel.
- Migration 0001 über Alembic. Migration 0002 ergänzt:
- `users`: lokales Konto, Anzeigename, Passwort-Hash, Quelle, feste Rolle, Aktivierung, Passwortwechselpflicht, verschlüsseltes TOTP-Geheimnis, Replay-Schutz und gehashte einmalige Recovery-Codes.
- `user_sessions`: Hash einer opaken Sitzungs-ID, Zuordnung, Anmeldestufe, Idle-/absolute Frist.
- `attempts`: keyed digests für Anmeldeversuchsbegrenzung.
- `organization`: Singleton-Organisationsdaten und validiertes/re-enkodiertes Logo mit MIME-Typ.
- `audit.actor`: Kontozuordnung, sofern verfügbar.

Benachrichtigungen, frei konfigurierbare Rollen, vollständiges unveränderbares Audit und OIDC folgen.


Migration 0003 ergänzt `users.directory_id` (eindeutige objectGUID, bei lokalen Konten NULL), die AD-Konfigurationsrevision und den letzten Revalidierungszeitpunkt je AD-Sitzung sowie `ldap_config` als Singleton mit Aktivierung, TLS-Verbindungsart, Server-FQDN, DNs, CA-Pem, verschlüsseltem Bind-Passwort und Revision. AD-Konten haben keinen Passwort-Hash und keine lokale MFA. Konfigurationsrevisionen machen alte AD-Sitzungen ungültig.

Migration 0004 ergänzt `kerberos_config` (Singleton mit Aktivierung, Realm, Automatik und Revision), `user_sessions.kerberos_revision` (NULL bei lokalen und LDAP-Passwortsitzungen) sowie `kerberos_replay` mit SHA-256-Hash jedes akzeptierten Tokens und UTC-Zeitpunkt. Replay-Einträge werden bei folgenden Anmeldungen nach 24 Stunden entfernt. Die Keytab und Kerberos-Tickets werden nicht gespeichert. Die Konfigurationsrevision und LDAP-Revision werden bei geschützten Zugriffen geprüft.
