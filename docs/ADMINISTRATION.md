# Administrationshandbuch VAMIREO.linkprotect

Entwicklungsstand, nicht für den Produktivbetrieb freigegeben. Die Anbindung an das Proxmox Mail Gateway steht vor dem Pilotbetrieb; siehe Abschnitt 9.

## 1. Grundsätze

- Administration ist nur mit **lokalen Konten** und Zwei-Faktor-Anmeldung möglich. Sie funktioniert auch, wenn das Active Directory ausfällt.
- Administrative Konten haben **keine fachlichen Rechte** und sehen keine Links. Wer beides braucht, bekommt zwei Konten, zum Beispiel ein AD-Konto für die Linkprüfung und `admin.muster` für Sys.
- Niemand kann die eigene Rolle oder das eigene Konto ändern. Legen Sie deshalb ein zweites Administrationskonto an.

## 2. Benutzer und Rechte

### 2.1 Benutzer

„Benutzer anlegen“ erstellt ein lokales Konto mit Startpasswort. Danach weisen Sie unter „Bearbeiten“ eine Rolle zu. Neue Konten haben immer die Rolle „Keine Rechte“.

AD-Konten entstehen bei der ersten Anmeldung von selbst. Mit „Aus dem AD übernehmen“ legen Sie ein Konto vorab an und kopieren auf Wunsch die fachliche Rolle einer anderen Person.

Unter „Bearbeiten“ finden Sie außerdem:

- **Konto ist aktiv:** Ein deaktiviertes Konto wird sofort abgemeldet.
- **Passwort zurücksetzen:** zeigt einmalig ein neues Startpasswort.
- **Zwei-Faktor zurücksetzen:** Die Person richtet die Authenticator-App bei der nächsten Anmeldung neu ein.
- **Auf AD umstellen:** ordnet ein lokales Konto ohne Sys-Rechte einem AD-Konto zu. Passwort, Zwei-Faktor und Rolle werden dabei entfernt.

### 2.2 Rollen und Rechte

Jedes Konto hat genau eine Rolle. Eine Rolle gehört entweder zum Sys-Bereich oder zum Fachbereich. Mitgeliefert sind „Keine Rechte“, „Systemadministration“ und „Linkprüfung“. Eigene Rollen legen Sie mit „Rolle anlegen“ an, zum Beispiel eine Rolle, die nur Statistik und Protokoll sieht.

Sys-Rechte kann nur vergeben, wer sie selbst besitzt. Eine Rolle lässt sich erst löschen, wenn kein Konto sie mehr hat. Änderungen wirken sofort.

## 3. Organisation

Name, Kurzname und Kontaktdaten erscheinen in Kopfzeile, Portal und E-Mails. Das Logo (PNG, JPEG oder WebP bis 1 MB) ersetzt das Produktlogo oben links, auf der Anmeldeseite und im Portal. Jede Datei wird vor dem Speichern auf Schadsoftware geprüft. Ist der Virenscanner nicht bereit, bleibt das bisherige Logo erhalten. Direkt nach der Installation lädt ClamAV zuerst seine Signaturen.

## 4. Anbindungen

### 4.1 Verzeichnisdienst (LDAP)

1. Domänencontroller mit vollem DNS-Namen eintragen und LDAPS (636) oder STARTTLS (389) wählen.
2. Base-DN, Dienstkonto mit reinen Leserechten und dessen Passwort eintragen. Das Dienstkonto können Sie als `name@domäne`, `DOMÄNE\name` oder als vollständigen Bind-DN angeben.
3. Bei eigener Zertifizierungsstelle deren Zertifikat als PEM einfügen. Zertifikat und Hostname werden immer geprüft.
4. Genau eine Zugangsgruppe angeben. Verschachtelte Gruppen werden aufgelöst.
5. „Verbindung testen“, dann aktivieren und speichern.

Rechte kommen nie aus dem AD. Laufende AD-Sitzungen werden spätestens nach 15 Minuten erneut geprüft. Jede Änderung an dieser Seite beendet alle AD-Sitzungen.

### 4.2 Windows-Anmeldung (Kerberos)

Voraussetzung ist ein aktiver Verzeichnisdienst derselben Domäne und eine Keytab auf dem Server (siehe `docs/INSTALLATION.md`). Die Seite zeigt den erwarteten Dienstprinzipal, Schlüsselversion und Verschlüsselungstyp, aber nie Schlüssel. Erst wenn keine Probleme angezeigt werden, lässt sich die Anmeldung aktivieren.

Verteilen Sie die Browser-Einstellungen per Gruppenrichtlinie, begrenzt auf den genauen Hostnamen:

- **Edge und Chrome:** `AuthServerAllowlist` mit dem Hostnamen ohne Platzhalter, die Adresse in der lokalen Intranetzone.
- **Firefox:** `network.negotiate-auth.trusted-uris` mit der genauen HTTPS-Adresse.
- Kein NTLM und keine Delegation. Die Uhrzeit von Clients, Domänencontroller und Server muss übereinstimmen.

Testen Sie zuerst die Schaltfläche und schalten Sie erst danach die automatische Anmeldung ein. Zum Tausch der Keytab: Windows-Anmeldung ausschalten, Datei ersetzen, `docker compose up -d --force-recreate backend` ausführen, Status prüfen, wieder einschalten.

### 4.3 E-Mail-Versand

- **Mailserver:** Server, Port, STARTTLS oder TLS, Absender und Antwortadresse. Das Zertifikat wird immer geprüft. „Testnachricht senden“ verwendet die Angaben im Formular, auch vor dem Speichern.
- **Internes Relay (Port 25):** „Unverschlüsselt, nur internes Relay“ ist für Mailserver gedacht, die nur im internen Netz erreichbar sind. Sie müssen das ausdrücklich bestätigen. Benutzername und Passwort entfallen, damit sie nie im Klartext übertragen werden. Der Mailserver muss deshalb E-Mails von der Adresse des Linkprotect-Servers ohne Anmeldung annehmen.
- **Vorlagen:** Betreff und Text mit Platzhaltern und Vorschau. „Zurücksetzen“ stellt den mitgelieferten Text wieder her.
- **Versandprotokoll:** Status und Fehler jeder E-Mail, erneutes Senden möglich. Den Inhalt sieht nur, wer das Recht dazu hat.

Kann eine E-Mail nicht zugestellt werden, folgen weitere Versuche nach 1, 5 und 15 Minuten, 1 Stunde und dann alle 4 Stunden, bis die eingestellte Anzahl erreicht ist. Danach erhält die Administration eine Benachrichtigung. E-Mails enthalten nie die Adresse eines geschützten Links.

## 5. System

### 5.1 Einstellungen

| Einstellung | Vorgabe | Wirkung |
|---|---|---|
| Links verfügbar für (Tage) | 7 | Danach ist ein geschützter Link nicht mehr zu öffnen, die Zieladresse wird gelöscht. Gilt für neu eingehende E-Mails. |
| Vorgabe und Höchstdauer für Freigaben | 7 / 30 | Freigaben sind immer befristet. |
| Abmelden ohne Aktivität | 30 Minuten | gilt für alle Konten |
| Abmelden spätestens nach | 10 Stunden | gilt für alle Konten |
| Löschfrist gelesene Benachrichtigungen | 90 Tage | |
| Löschfrist Versandprotokoll | 90 Tage | |
| Löschfrist Protokolle | 24 Monate | gilt für Audit und fachliches Protokoll |
| E-Mails zu Freigabeanfragen | alle Linkprüfer persönlich | Wahlweise nur an eine gemeinsame Adresse, zum Beispiel ein Ticketsystem, oder an beide. In der Anwendung sehen alle Linkprüfer neue Anfragen weiterhin über die Glocke. Die Entscheidung geht immer an die anfragende Person. |
| Update-Mitteilungen | an | einmalig je Version an alle aktiven Konten mit E-Mail-Adresse |

Unter „VAMIREO-Anwendungen“ pflegen Sie die Verweise unten in der Navigation. Die Adresse der Anwendung steht nur in der Datei `.env` (`PUBLIC_URL`), weil Sitzungen, Windows-Anmeldung und alle geschützten Links daran gebunden sind.

**Zur Linkdauer:** Ist ein Link abgelaufen, kann auch die IT die Zieladresse nicht mehr ermitteln. Wählen Sie die Dauer so, dass Mitarbeitende nach Urlaub oder Krankheit ihre E-Mails noch bearbeiten können.

### 5.2 Audit-Protokoll

Es zeigt Anmeldungen, Fehlversuche und alle Änderungen im Sys-Bereich mit alten und neuen Werten, aber ohne Geheimnisse. Einträge können nur angefügt werden; die Datenbank verhindert Änderungen. Fachliche Vorgänge stehen in einem eigenen Protokoll im Fachbereich.

## 6. Betrieb auf dem Server

Alle Befehle im Installationsverzeichnis ausführen.

### 6.1 Zustand prüfen

`docker compose ps` zeigt alle Dienste; jeder muss „healthy“ sein. Die Logs (`docker compose logs backend`) sind im JSON-Format und enthalten keine Namen, Adressen oder Links. Jede Zeile hat eine Anfrage-Kennung, die der Browser im Antwortkopf `X-Request-ID` ebenfalls erhält.

### 6.2 Backup und Wiederherstellung

- `scripts/backup.sh` legt unter `backups/` eine verschlüsselte Datei an. Sie enthält Datenbank, `.env` und Keytab. Richten Sie einen täglichen Zeitplan ein und kopieren Sie die Dateien auf ein anderes System.
- Das Kennwort liegt in `secrets/backup.pass`. **Bewahren Sie es getrennt vom Server auf.** Ohne Kennwort ist kein Backup lesbar.
- `scripts/restore.sh backups/DATEI` ersetzt den gesamten Datenbestand. Auf einem neuen Server übernimmt das Skript auch die `.env`.

### 6.3 Update

`scripts/update.sh v0.4.6` (mit der gewünschten Version) sichert zuerst, holt dann die Version, baut die Container und aktualisiert die Datenbank. Schlägt etwas fehl, zeigt das Skript die Befehle für den Rückweg.

### 6.4 Notfallzugang

Hat niemand mehr Zugang, helfen auf dem Server:

- `docker compose exec backend python -m app.cli reset-password NAME`
- `docker compose exec backend python -m app.cli reset-mfa NAME`

Beide Befehle gelten nur für lokale Konten, beenden deren Sitzungen und werden protokolliert.

### 6.5 Links auf der Kommandozeile

Für Tests und Notfälle: `docker compose exec backend python -m app.cli list`, dazu `inspect ID`, `approve ID`, `deny ID` und `rule allow|deny|remove DOMAIN`. `inspect` zeigt die vertrauliche Zieladresse im Klartext; nicht kopieren oder öffnen.

## 7. Löschung

Einmal je Stunde löscht das System abgelaufene Links samt Anfragen, abgelaufene Freigaben und Regeln, beendete Sitzungen und alles, was die Fristen aus Abschnitt 5.1 überschreitet. Gelöschte Daten bleiben in älteren Backups enthalten; löschen Sie auch diese nach Ihrer Frist.

## 8. Störungen

| Anzeichen | Ursache und Abhilfe |
|---|---|
| Logo oder Profilbild wird abgelehnt | ClamAV ist nicht bereit: `docker compose ps clamav`, Zugriff auf den Signaturserver prüfen. |
| „Der Mailserver hat die Empfängeradresse abgelehnt.“ | Bei einem internen Relay erlaubt der Mailserver die Adresse des Linkprotect-Servers meist noch nicht; dort als vertrauenswürdig eintragen. |
| E-Mails bleiben „Wartet“ | Dienste `worker` und `scheduler` prüfen. |
| Niemand kann sich mit AD-Konto anmelden | „Verbindung testen“ unter Verzeichnisdienst; Zertifikat und Passwort des Dienstkontos prüfen. |
| Anmeldung meldet zu viele Versuche | Zehn Minuten warten; die Sperre gilt je Konto und Adresse. |
| Windows-Anmeldung zeigt Probleme | Hinweise auf der Seite beachten; meist Uhrzeit, Dienstprinzipal oder Schlüsselversion. |
| „Ungültige Herkunft der Anfrage.“ | `PUBLIC_URL` stimmt nicht mit der Adresse im Browser überein. |

## 9. Proxmox Mail Gateway

Eine Erweiterung der vorhandenen Aktion „Defang“ ersetzt Links in eingehenden E-Mails durch Portaladressen. Installation, Pilot und Rückweg beschreibt die Installationsanleitung, Abschnitt 9.

### 9.1 Was mit einer E-Mail geschieht

- **Links und sichtbare Adressen** führen zum Portal. Das Ziel steht entschärft daneben, zum Beispiel `hxxps://example[.]org`.
- **Bilder** von öffentlichen Webservern bleiben erhalten. Ob sie sofort geladen werden, entscheidet das E-Mail-Programm. Der Absender kann beim Laden erkennen, dass die E-Mail geöffnet wurde. Abschalten: `"remote_images": false` in `/etc/pmg/linkprotect.json` ergänzen.
- **Entfernt** werden Bildadressen mit IP-Adresse, internem Namen oder Sonderport, Formularziele, Stylesheets, Skripte, eingebettete Seiten und automatische Weiterleitungen.
- **Weitergeleitete E-Mails** im Anhang werden ebenso behandelt.
- **Nicht zulässige Adressen**, etwa IP-Adressen oder Sonderports, werden entschärft.
- **Portaladressen in Antworten** bleiben erhalten.

### 9.2 Wenn etwas nicht funktioniert

Bei jeder Störung wird entschärft; ein ursprünglicher Link kommt nicht durch. Nach einem Fehler fragt das Gateway eine Minute lang nicht erneut an, damit E-Mails nicht aufgehalten werden. Bereits entschärfte E-Mails werden nicht nachträglich geschützt.

| Meldung im Protokoll des Mailfilters | Bedeutung |
|---|---|
| `keine Verbindung` | Portal nicht erreichbar, zu langsam oder Zertifikat ungültig |
| `Antwort 403` | Der HTTPS-Proxy lässt die Adresse des Gateways nicht zu (Installationsanleitung, Abschnitt 3) |
| `Antwort 401` | `GATEWAY_KEY` stimmt nicht mit `.env` überein |
| `Konfiguration … nicht lesbar` | `/etc/pmg/linkprotect.json` fehlt oder der Mailfilter darf sie nicht lesen |

### 9.3 Grenzen

- Links in PDF- und Office-Dateien, in Terminen, Archiven, verschlüsselten E-Mails und QR-Codes werden nicht erkannt.
- Digitale Signaturen (S/MIME, PGP) werden ungültig, sobald in der E-Mail ein Link ersetzt wird.
- Je E-Mail werden höchstens 1.000 verschiedene Links geschützt, weitere werden entschärft.
- Die Adresse zum Abbestellen, die manche Mailprogramme aus dem Kopf der E-Mail anzeigen, bleibt unverändert.
