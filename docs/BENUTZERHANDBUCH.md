# Benutzerhandbuch – Entwicklungsstand 0.2.0, 28.12.2026

Nur Testbetrieb. Link aus einer fiktiven Testmail öffnen. Das Warnportal zeigt eine entschärfte Ziel-Domain. „Prüfung bei der IT anfordern“ merkt den Link zur Prüfung vor (keine E-Mail in dieser Version). „Status aktualisieren“ prüft später erneut. Ein freigegebener Link kann nur nach Bestätigung bewusst geöffnet werden. Sperre oder abgelaufene Referenz verhindern die Freigabe. Abbrechen beendet den Aufruf, ohne die externe Webseite zu laden. Auch freigegebene Webseiten können gefährlich sein. Niemals vertrauliche Daten auf unbekannten Webseiten eingeben.


## Lokale Konten

Öffne die Anwendung unter /app. Melde dich mit Benutzername und Passwort an. Beim ersten Anmelden ist ein neues Passwort und ein TOTP-Authenticator erforderlich. Bewahre die Wiederherstellungscodes getrennt und sicher auf.

## Linkprüfung

Ein separates Linkprüfer-Konto zeigt die registrierten Links und deren entschärfte Zieladressen. Prüfanfrage bewusst freigeben oder sperren. Ein freigegebener Link ist nicht automatisch sicher.

## Sys

Nur Systemadministratoren erhalten die Sys-Navigation. Unter Organisation lassen sich die Angaben der Organisation und das Logo ändern. Bei fehlgeschlagener Dateiprüfung bleibt das vorherige Logo erhalten. Unter Benutzer können lokale Konten verwaltet und feste Rollen getrennt zugewiesen werden. Die Software-Info, der Changelog und das Handbuch informieren über den Entwicklungsstand. Dark Mode kann in den persönlichen Einstellungen gewählt werden.


## AD-Konto

Sofern Sys die Anbindung aktiviert hat, können Mitglieder der zugelassenen AD-Gruppe dasselbe Anmeldeformular mit ihrem gewohnten AD-Benutzernamen und Passwort nutzen. Die erste Anmeldung legt ein Konto ohne Rechte an; fachliche Rechte weist die IT in der Anwendung zu. Das AD-Passwort wird ausschließlich im AD verwaltet. Bei Gruppenausschluss, Sperre oder nicht verifizierbarer Sitzung ist eine erneute Anmeldung erforderlich. Lokale Systemadministratoren melden sich weiterhin unabhängig vom AD mit Passwort und TOTP an.

## Windows-Anmeldung

Wenn die IT die Windows-Anmeldung aktiviert hat, kann auf dem Domänen-PC oder Terminalserver die Schaltfläche „Mit Windows-Anmeldung anmelden“ genutzt werden. Die Anmeldung verwendet das Ticket des bereits angemeldeten Windows-Kontos; das Passwort wird nicht erneut eingegeben. Je nach Sys-Einstellung erfolgt der erste Versuch automatisch. Bei einem Fehler kann das normale Anmeldeformular genutzt werden. Die Rechte entsprechen dem AD-Konto; neue Konten haben zunächst keine fachlichen Rechte. Nach einer bewussten Abmeldung erfolgt im selben Browser-Tab keine automatische Wiederanmeldung.
