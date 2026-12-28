# Datenmodell

Stand 0.4.2, Migration 0005. Alle Zeitpunkte in UTC. Quelle ist `backend/app/models.py`.

## Links

| Tabelle | Inhalt | Beziehungen und Löschung |
|---|---|---|
| `links` | Kennung, Domain, Protokoll, verschlüsselte Adresse, Prüfsumme, Zustand, Ablauf, Öffnungen | bei Ablauf gelöscht |
| `link_requests` | angemeldete Person, die eine Prüfung angefordert hat | `links`, `users`; wird mit beiden gelöscht |
| `url_decisions` | Entscheidung je Prüfsumme der Adresse: Domain, Ergebnis, Notiz, Ablauf, Person | bei Ablauf gelöscht; Sperren ohne Ablauf bleiben |
| `domain_rules` | Regel je exakter Domain, Notiz, Ablauf | bei Ablauf gelöscht |
| `daily_stats` | Anzahl je Tag und Kennzahl | ohne Personen- oder Linkbezug |

`links.state` kennt `new` und `requested`. `approved` und `denied` stammen aus Versionen vor 0.3.0 und werden weiter beachtet. Der angezeigte Status wird bei jeder Abfrage aus Entscheidung, Regel und Zustand berechnet.

## Konten

| Tabelle | Inhalt |
|---|---|
| `users` | Name, E-Mail, Quelle (`local`, `ad`), `objectGUID`, genau eine Rolle, Passwort-Hash, verschlüsseltes TOTP-Geheimnis, Codes als Hash, Profilbild, E-Mail-Auswahl |
| `roles` | Name, Bereich (`sys` oder `work`), Rechte, Änderungsnummer |
| `user_sessions` | Hash der Kennung, Anmeldestufe, Fristen, AD- und Kerberos-Stand |
| `auth_attempts` | Zähler je Prüfsumme aus Konto oder Adresse |
| `kerberos_replay` | Hash verwendeter Tickets, 24 Stunden |

## Konfiguration

`organization`, `settings`, `ldap_config`, `kerberos_config`, `smtp_config` und `mail_templates`. Passwörter sind verschlüsselt, der Schlüssel steht nur in `.env`. Änderungsnummern (`revision`) verhindern stilles Überschreiben und beenden Sitzungen nach Änderungen an AD und Kerberos.

## Vorgänge

| Tabelle | Inhalt |
|---|---|
| `notifications` | Person, Art, Text, Ziel, gelesen am |
| `mail_messages` | Vorlage, Empfänger, Inhalt, Status, Versuche, nächster Versuch, Reservierung |
| `audit` | Ereignis, Objekt, Person, Bereich, Details. Trigger in PostgreSQL verhindern Ändern und Leeren; Löschen ist nur der Aufbewahrungsaufgabe möglich |

## Migrationen

0001 Links, Regeln, Audit · 0002 Konten, Sitzungen, Organisation · 0003 LDAP · 0004 Kerberos · 0005 Rollen, Einstellungen, E-Mail, Benachrichtigungen, Entscheidungen, Statistik, unveränderliches Audit.
