# Installation und Betrieb

Entwicklungsstand 0.4.6, **nicht für den Produktivbetrieb freigegeben**. Bitte auf einer Testmaschine und mit fiktiven Links verwenden. Die Einrichtung in der Oberfläche beschreibt das [Administrationshandbuch](ADMINISTRATION.md).

## 1. Voraussetzungen

- Linux-Server mit Docker ab Version 25 und Docker Compose ab Version 2.24, dazu `git`, `python3` und `gpg`
- etwa 4 GB Arbeitsspeicher; der Virenscanner ClamAV braucht davon rund 1,5 GB
- eine eigene HTTPS-Adresse, zum Beispiel `https://linkprotect.example.org`, und ein vorgelagerter HTTPS-Proxy
- ausgehende Verbindungen: beim Bauen zu den Paketquellen, im Betrieb nur ClamAV-Signaturen, Domänencontroller und Mailserver

## 2. Installieren

```sh
git clone https://github.com/tomi-w80/VAMIREO.linkprotect.git
cd VAMIREO.linkprotect
sh scripts/install.sh https://linkprotect.example.org 8490
```

Das Skript

1. legt `.env` mit zufälligen Schlüsseln an,
2. legt das Backup-Kennwort `secrets/backup.pass` an,
3. baut und startet alle Dienste und wartet, bis sie bereit sind,
4. zeigt **einmalig** das Startpasswort des Kontos `admin`.

Bewahren Sie `.env` und `secrets/backup.pass` getrennt vom Server auf. Geht `URL_ENCRYPTION_KEY` verloren, sind gespeicherte Zieladressen und Zugangsdaten nicht mehr lesbar. Wird `TOKEN_SIGNING_KEY` geändert, sind alle bereits zugestellten geschützten Links ungültig.

## 3. HTTPS-Proxy davor schalten

Der Dienst lauscht auf `127.0.0.1:8490`. Veröffentlichen Sie ihn nur über den HTTPS-Proxy. Beispiel für nginx:

```nginx
location / {
    proxy_pass http://127.0.0.1:8490;
    proxy_set_header Host $host;
    proxy_set_header X-Forwarded-For $remote_addr;
    proxy_buffer_size 40k;
    proxy_buffers 4 40k;
    client_max_body_size 2m;
}
# Links registriert nur das Mail-Gateway, bei einem Cluster jeder Knoten.
location /api/gateway/ {
    allow 192.0.2.10;
    deny all;
    proxy_pass http://127.0.0.1:8490;
    proxy_set_header Host $host;
    proxy_set_header X-Forwarded-For $remote_addr;
}
large_client_header_buffers 4 40k;
```

- Ersetzen Sie `192.0.2.10` durch die Adresse, mit der Ihr Mail-Gateway am Proxy ankommt. Alle anderen erhalten dort die Antwort 403. Die Schnittstelle ist zusätzlich durch den `GATEWAY_KEY` geschützt.

- Steht der Proxy auf einem anderen Server, tragen Sie in `.env` `HTTP_BIND` und in `TRUSTED_PROXY` dessen Adresse ein. Nur von dort wird die Client-Adresse übernommen; sie dient ausschließlich der Begrenzung von Anmeldeversuchen.
- `Authorization` und `WWW-Authenticate` müssen für die Windows-Anmeldung unverändert durchgereicht werden.
- Schalten Sie das Protokollieren von Kopfzeilen und Inhalten am Proxy ab. Die Kennung eines Links steht im hinteren Teil der Adresse nach `#` und wird vom Browser nie an einen Server gesendet.
- `PUBLIC_URL` muss genau der Adresse im Browser entsprechen. Jede Installation legt sie selbst fest. Wählen Sie die Adresse endgültig, denn Links in zugestellten E-Mails zeigen dauerhaft darauf.
- Das Zertifikat muss genau für diesen Namen gelten. Ein Wildcard-Zertifikat deckt nur eine Ebene ab: `*.example.org` gilt nicht für `linkprotect.it.example.org`.

Danach `https://<Ihre Adresse>/app` öffnen, als `admin` anmelden, Passwort ändern und die Zwei-Faktor-Anmeldung einrichten.

## 4. Netzwerk begrenzen

Nur der Dienst `proxy` hat einen Port nach außen. `backend` und `worker` dürfen über das Netz `egress` ausgehende Verbindungen aufbauen. Begrenzen Sie diese an der Firewall des Servers auf Domänencontroller (636 oder 389), Mailserver (587, 465 oder 25 beim internen Relay) und DNS. `clamav` lädt Signaturen über ein eigenes Netz.

## 5. Windows-Anmeldung vorbereiten (optional)

Ein eigenes AD-Dienstkonto ohne administrative Rechte und ohne Delegation anlegen. Dem Konto den eindeutigen Dienstprinzipal `HTTP/<Hostname aus PUBLIC_URL>` zuordnen, AES128 und AES256 aktivieren und danach eine Keytab nur für diesen Prinzipal exportieren. Kein RC4, kein DES, keine weiteren Prinzipale. Schlüssel und Passwörter nie in Shell-Verlauf, Tickets oder GitHub schreiben.

```sh
sudo install -d -m 0700 secrets
# Quelle ist die von Ihrer AD-Administration bereitgestellte Datei.
sudo install -o 10001 -g 10001 -m 0400 /geschuetzter/pfad/http.keytab secrets/kerberos.keytab
```

In `.env` eintragen:

```sh
COMPOSE_FILE=compose.yaml:compose.kerberos.yaml
```

Dann `docker compose up -d` ausführen. Das Backup muss die Keytab lesen können und braucht deshalb Administratorrechte auf dem Server.

## 6. Backup und Wiederherstellung

```sh
sh scripts/backup.sh
sh scripts/restore.sh backups/linkprotect-0.4.6-JJJJMMTTTHHMMSSZ.tar.gpg
```

Beispiel für ein tägliches Backup per Cron, mit Löschung nach 30 Tagen:

```sh
15 2 * * * cd /opt/VAMIREO.linkprotect && sh scripts/backup.sh >/dev/null && find backups -name 'linkprotect-*.tar.gpg' -mtime +30 -delete
```

Kopieren Sie die Dateien zusätzlich auf ein anderes System. **Neuer Server:** Repository in derselben Version holen, `secrets/backup.pass` zurücklegen, `docker compose build` ist nicht nötig, `sh scripts/restore.sh DATEI` genügt; `.env` kommt aus dem Backup. Gemessene Dauer mit kleinem Testbestand und vorhandenem Build-Zwischenspeicher: unter 30 Sekunden.

## 7. Update

```sh
sh scripts/update.sh v0.4.6
```

Das Skript sichert zuerst, holt die angegebene Version, baut und migriert. Bei einem Fehler zeigt es die Befehle für den Rückweg.

**Von 0.2.0 auf 0.3.0:** Einmalig von Hand, weil die Skripte erst mit 0.3.0 kommen. Zuerst sichern Sie Datenbank und `.env`, danach holen Sie den neuen Stand. Anschließend:

```sh
umask 077; mkdir -p secrets; python3 -c 'import secrets; print(secrets.token_urlsafe(32))' > secrets/backup.pass
```

```sh
sh scripts/update.sh
```

`LINK_TTL_HOURS` in `.env` hat keine Wirkung mehr; die Dauer steht in Sys → Einstellungen.

## 8. Deinstallation

1. Gateway-Erweiterung entfernen (Abschnitt 9.6) und prüfen, dass wieder die bisherige Defang-Regel greift.
2. `sh scripts/uninstall.sh` entfernt Container und Images und behält die Daten.
3. `sh scripts/uninstall.sh --daten` löscht zusätzlich die Datenbank. Danach funktionieren geschützte Links in bereits zugestellten E-Mails nicht mehr.

## 9. Proxmox Mail Gateway anbinden

Voraussetzung ist ein Proxmox Mail Gateway 9.1, in dem es bereits die eigene Aktion „Defang“ gibt (`PMG::RuleDB::Defang`). Die Erweiterung ergänzt diese Aktion um zwei Modi:

| Modus | Wirkung |
|---|---|
| `linkprotect` | Links führen zum Portal. Ist das Portal nicht erreichbar oder die Adresse nicht zulässig, wird der Link entschärft. |
| `inert` | Alle Links werden entschärft, ohne Verbindung zum Portal. |

Die bisherigen Modi `hxxp` und `redirect` führen weiterhin Ihre ursprüngliche `Defang.pm` aus. **Die Installation allein ändert also keine E-Mail.**

**Stand der Prüfung:** Die Erweiterung wurde mit dem Quellcode von pmg-api 9.1.11 geprüft, nicht auf einem laufenden Gateway. Gehen Sie deshalb in der folgenden Reihenfolge vor, außerhalb der Hauptzeiten und mit einer aktuellen Sicherung des Gateways.

### 9.1 Installieren

Das Gateway muss die Adresse des Portals über HTTPS mit gültigem Zertifikat erreichen. Kopieren Sie das Verzeichnis `pmg` vom Linkprotect-Server auf das Gateway:

```sh
scp -r pmg root@mailgateway.example.org:/root/linkprotect-pmg
```

Auf dem Gateway:

```sh
sh /root/linkprotect-pmg/install.sh
```

Das Skript lädt die Erweiterung zuerst in einem Prüfverzeichnis mit den Modulen des Gateways. Erst wenn das gelingt, fragt es nach Portaladresse und `GATEWAY_KEY` (steht in `.env` des Linkprotect-Servers), sichert Ihre `Defang.pm` nach `/var/backups/linkprotect` und startet `pmg-smtp-filter`, `pmgdaemon` und `pmgproxy` neu. Während des Neustarts nimmt das Gateway kurz keine E-Mails an; andere Server stellen sie danach erneut zu. Startet ein Dienst nicht, stellt das Skript die ursprüngliche Datei wieder her.

Die Zugangsdaten liegen in `/etc/pmg/linkprotect.json`, lesbar nur für root und den Mailfilter. Bei einer eigenen Zertifizierungsstelle ergänzen Sie dort `"ca_file": "/pfad/zur/ca.pem"`. Sollen Bilder von fremden Servern entfernt werden, ergänzen Sie `"remote_images": false`. In einem Cluster wiederholen Sie die Installation auf jedem Knoten.

### 9.2 Ohne Mailverkehr prüfen

Verbindung zum Portal:

```sh
perl /root/linkprotect-pmg/linkprotect-check
```

Eine gespeicherte E-Mail (`.eml`) aufbereiten, ohne sie zuzustellen:

```sh
perl /root/linkprotect-pmg/linkprotect-check --mail /root/beispiel.eml > /root/ergebnis.eml
```

Öffnen Sie `ergebnis.eml` in Ihrem Mailprogramm. Die Links werden dabei wirklich im Portal registriert.

### 9.3 Pilot mit einem Postfach

1. Aktion anlegen. Die Weboberfläche des Gateways kennt den neuen Modus nicht, deshalb über die Konsole:

```sh
pmgsh create /config/ruledb/action/defang --name 'Linkprotect Pilot' --defang-mode linkprotect
```

2. In der Weboberfläche unter „Mail-Filter → Wer-Objekte“ ein Objekt nur mit dem Testpostfach anlegen.
3. Eine Regel anlegen: Richtung „In“, Empfänger (An) = dieses Objekt, Aktion = „Linkprotect Pilot“, Priorität **knapp über der bisherigen Defang-Regel**, zum Beispiel 55 bei bisher 50. So laufen Sperrlisten, Virenprüfung und Quarantäne weiterhin zuerst. Erst dann aktivieren.
4. Kontrollieren, dass die Aktion wirklich zugeordnet ist. Unter der Regel müssen das Testpostfach und `protect links (VAMIREO.linkprotect …)` stehen:

```sh
pmgdb dump --rules active | grep -A8 'Linkprotect Pilot'
```

Lautet der Pfad auf Ihrem Gateway anders, zeigt ihn `pmgsh ls /config/ruledb/action`. Speichern Sie die neue Aktion nicht im Bearbeitungsfenster der Weboberfläche, weil es den Modus zurücksetzen könnte.

Alle anderen Postfächer behandelt weiterhin nur die bisherige Regel. Für das Testpostfach läuft sie danach auch noch, lässt geschützte E-Mails aber unverändert.

### 9.4 Pilot auswerten

```sh
journalctl -u pmg-smtp-filter | grep linkprotect
```

Je E-Mail steht dort, wie viele Links geschützt und wie viele entschärft wurden, ohne Adressen. Prüfen Sie mindestens:

- E-Mails in Text und HTML, mit Umlauten, Weiterleitungen und Antworten, Newsletter
- Darstellung in Outlook, im Webmailer und auf dem Smartphone
- Portal angehalten (`docker compose stop proxy`): neue E-Mails müssen entschärfte Links enthalten

### 9.5 Ausweiten und abschalten

Nach der Abnahme erweitern Sie das Wer-Objekt schrittweise. **Sofort abschalten** können Sie jederzeit, indem Sie die Pilotregel deaktivieren; danach gilt wieder nur die bisherige Regel.

Für ein Update löschen Sie `/root/linkprotect-pmg` auf dem Gateway, kopieren das neue Verzeichnis dorthin und starten `install.sh` erneut. Zugangsdaten und Regeln bleiben erhalten. Nach einem Update von Proxmox prüfen Sie, ob Ihre eigene Defang-Aktion noch vorhanden ist: Proxmox kann die Dateien überschreiben, in denen sie eingetragen ist.

### 9.6 Entfernen

Zuerst alle Regeln und Aktionen mit den Modi `linkprotect` und `inert` löschen oder auf `hxxp` stellen, dann:

```sh
sh /root/linkprotect-pmg/install.sh --entfernen
```

Damit ist Ihre ursprüngliche `Defang.pm` wieder aktiv.
