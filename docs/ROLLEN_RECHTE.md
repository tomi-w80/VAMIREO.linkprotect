# Rollen und Rechte

Stand 0.4.6. Quelle ist `backend/app/authz.py`. Jeder Endpunkt prüft auf dem Server genau ein Recht.

## Grundregeln

- Jedes Konto hat **genau eine Rolle**, jede Rolle gehört zu **genau einem Bereich** (Sys oder Fachbereich).
- Neue Konten haben die Rolle „Keine Rechte“.
- Nur lokale Konten können Sys-Rollen erhalten. Bei AD-Konten ignoriert der Server Sys-Rechte auch dann, wenn sie in der Datenbank stünden.
- Niemand ändert die eigene Rolle. Sys-Rechte vergibt nur, wer sie selbst hat.
- Rollen gelten für die ganze Anwendung; Geltungsbereiche je Einrichtung gibt es nicht.

## Mitgelieferte Rollen

| Rolle | Bereich | Rechte |
|---|---|---|
| Keine Rechte | Fachbereich | nur eigene Anfragen, eigene Einstellungen, Info und Handbuch |
| Linkprüfung | Fachbereich | alle fachlichen Rechte |
| Systemadministration | Sys | alle Sys-Rechte, keine fachlichen |

## Fachliche Rechte

| Recht | Bedeutung |
|---|---|
| `link.read` | Übersicht und Links sehen (nur Domain) |
| `link.inspect` | vollständige Zieladresse entschärft ansehen, wird protokolliert |
| `link.decide` | freigeben, sperren, widerrufen; erhält Benachrichtigungen über neue Anfragen |
| `rule.read`, `rule.write` | Domain-Regeln sehen, ändern |
| `stats.read` | Statistik sehen |
| `link.audit` | fachliches Protokoll sehen |

## Sys-Rechte

| Bereich | Sehen | Ändern |
|---|---|---|
| Benutzer | `sys.users.read` | `sys.users.write` |
| Rollen | `sys.roles.read` | `sys.roles.write` |
| Organisation | `sys.organization.read` | `sys.organization.write` |
| Verzeichnisdienst | `sys.ldap.read` | `sys.ldap.write` |
| Windows-Anmeldung | `sys.kerberos.read` | `sys.kerberos.write` |
| E-Mail-Versand | `sys.mail.read` | `sys.mail.write` |
| Versandprotokoll | `sys.mail.log`, Inhalte: `sys.mail.content` | erneut senden: `sys.mail.log` |
| Einstellungen | `sys.settings.read` | `sys.settings.write` |
| Audit-Protokoll | `sys.audit.read` | nicht möglich |

## Zugriffe ohne Konto

- **Gateway-Schlüssel:** nur Links registrieren.
- **Portaladresse:** Status sehen, Prüfung anfordern und nach Freigabe öffnen, nur für diesen einen Link.
- **Kommandozeile auf dem Server:** Notfallzugang für Personen mit Serverzugriff, außerhalb des Rollenmodells.
