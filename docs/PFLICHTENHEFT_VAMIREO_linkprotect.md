# Fachliches Pflichtenheft VAMIREO.linkprotect

Stand: 28.12.2026 · Entwurf zur Abstimmung

Übergreifende Anforderungen stehen verbindlich in [VAMIREO.sys](https://github.com/tomi-w80/VAMIREO.sys/blob/main/TECHNISCHE_ANFORDERUNGEN_VAMIREO.md), Fassung 1.3 bei Projektstart. Sie werden nicht dupliziert.

| ID | Fachanforderung | Stufe |
|---|---|---|
| LP-01 | Eingehende externe Links aus Text-/HTML-Mails durch Referenzen auf das eigene Portal ersetzen. Keine externen Ziel-URLs in Token. Fehlerfall: sicher defangen, nie unbearbeitet durchlassen. Bilder von öffentlichen Webservern sind keine Links und bleiben erhalten, je Installation abschaltbar (entschieden am 28.12.2026). | MUSS |
| LP-02 | Portal: Domain im Klartext, aber nicht anklickbar (geändert und freigegeben am 28.12.2026, vorher entschärft), Status, verständlicher Warnhinweis, Abbruch, keine automatische Weiterleitung. | MUSS |
| LP-03 | Unbekannt standardmäßig sperren; Freigabe anfordern, Prüfung durch fachlich berechtigte IT-Person. Einzelne URL und zeitlich begrenzte Freigaben. | MUSS |
| LP-04 | Exakte Domain-Whitelist/-Blacklist, Sperre vor Freigabe, erneute Prüfung im Moment der Weiterleitung; HTTP- und nicht unterstützte Ziele gesperrt. | MUSS |
| LP-05 | Keine externen Cloud-Prüfdienste; optionale lokal gepflegte Bedrohungsdaten und Prüfregeln; keine Live-Fetches zum Start. | MUSS |
| LP-06 | Vertrauliche Ziel-URLs verschlüsseln, Token signieren, begrenzen und widerrufbar halten; keine URL-Parameter in Logs; datensparsame Fristen. | MUSS |
| LP-07 | Fachbereich mit Übersicht, Links, Regeln, Freigaben, Statistiken; Sys separat nach VAMIREO-Standard. | MUSS |
| LP-08 | Produktlogo als Vorgabe; Organisationslogo in Sys austauschbar, Wiederrücksetzung auf Produktlogo; auch Warnportal. | MUSS |
| LP-09 | IT-Benachrichtigung über Anträge und Benutzerbenachrichtigung über Freigaben nach Authentifizierung, über gemeinsamen SMTP-Dienst. Anträge wahlweise persönlich, an eine gemeinsame Adresse (Ticketsystem) oder an beide. | MUSS |
| LP-10 | Eigenständige Updates, Setup, PMG-Integration mit Testmodus, Backup, Deinstallation und Rollback; bestehende Defang-Regel beibehalten, bis Test erfolgreich ist. | MUSS |
| LP-11 | Mitarbeitende und Link-Prüfer fachlich getrennt; AD/Kerberos und lokales Sys mit 2FA; später zentrale SSO-Anbindung. | MUSS |
| LP-12 | Datenschutz: Löschfristen, keine Speicherung von Mailtext, Absendern oder Empfängern ohne begründeten Bedarf; nachvollziehbare Audit-Ereignisse. | MUSS |

Nicht Bestandteil der ersten Phase: Live-Webseitenanalyse, QR-Code-/Anhangserkennung, externe URL-Reputationsdienste. Eine Freigabe ist keine Garantie für sichere Inhalte; nachfolgende Redirects/DNS können sich ändern. Die verbindliche Abnahme erfolgt erst nach allen MUSS-Punkten.

## Abweichungen von VAMIREO.sys zur Freigabe

Diese Abweichungen von MUSS-Vorgaben sind umgesetzt. Der Auftraggeber hat am 28.12.2026 entschieden: A-04 ist freigegeben, A-01 ist für linkprotect nicht notwendig, A-02 und A-03 bleiben **vorerst** so (LP-OE09).

| Nr. | Vorgabe | Abweichung | Begründung |
|---|---|---|---|
| A-01 | TA-SSO01 bis SSO10: gemeinsame Anmeldung | fehlt | Der zentrale Anmeldedienst existiert noch nicht. LDAP und Windows-Anmeldung sind vorhanden. |
| A-02 | TA-M08: öffentliche Basisadresse in Sys → Einstellungen | steht nur in `.env`, in Sys sichtbar | Zugestellte Links, Sitzungen und Windows-Anmeldung hängen an dieser Adresse. Ein Tippfehler in der Oberfläche würde die Anmeldung für alle sperren. |
| A-03 | TA-X02: Quarantäne bei Virenbefund | Datei wird abgewiesen und nicht gespeichert | Es gibt nur Logo und Profilbild. Eine Aufbewahrung schadhafter Bilder hätte keinen Nutzen. |
| A-04 | TA-M01: E-Mail-Versand nur mit STARTTLS oder SMTPS | zusätzlich unverschlüsselt an ein internes Relay, nur nach Bestätigung und ohne Anmeldung | Manche Mailserver sind nur intern über Port 25 erreichbar. VAMIREO.recruiting verfährt ebenso. Vorgabe bleibt STARTTLS; es werden keine Zugangsdaten übertragen, und E-Mails enthalten nie die Adresse eines geschützten Links. |
