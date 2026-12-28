# Installation und Betrieb

Entwicklungsstand 0.3.0, **nicht für den Produktivbetrieb freigegeben**. Bitte auf einer Testmaschine und mit fiktiven Links verwenden. Die Einrichtung in der Oberfläche beschreibt das [Administrationshandbuch](ADMINISTRATION.md).

## 1. Voraussetzungen

- Linux-Server mit Docker ab Version 25 und Docker Compose ab Version 2.24, dazu `git`, `python3` und `gpg`
- etwa 4 GB Arbeitsspeicher; der Virenscanner ClamAV braucht davon rund 1,5 GB
- eine eigene HTTPS-Adresse, zum Beispiel `https://linkprotect.example.org`, und ein vorgelagerter HTTPS-Proxy
- ausgehende Verbindungen: beim Bauen zu den Paketquellen, im Betrieb nur ClamAV-Signaturen, Domänencontroller und Mailserver

## 2. Installieren

```sh
git clone https://github.com/tomi-w80/VAMIREO.linkprotect.git
cd VAMIREO.linkprotect
git checkout claude/nifty-maxwell-22ut4l
sh scripts/install.sh https://linkprotect.example.org 8490
```

Der Zweig ist nur bis zur Übernahme nach `main` nötig. Das Skript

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
large_client_header_buffers 4 40k;
```

- Steht der Proxy auf einem anderen Server, tragen Sie in `.env` `HTTP_BIND` und in `TRUSTED_PROXY` dessen Adresse ein. Nur von dort wird die Client-Adresse übernommen; sie dient ausschließlich der Begrenzung von Anmeldeversuchen.
- `Authorization` und `WWW-Authenticate` müssen für die Windows-Anmeldung unverändert durchgereicht werden.
- Schalten Sie das Protokollieren von Kopfzeilen und Inhalten am Proxy ab. Die Kennung eines Links steht im hinteren Teil der Adresse nach `#` und wird vom Browser nie an einen Server gesendet.
- `PUBLIC_URL` muss genau der Adresse im Browser entsprechen.

Danach `https://<Ihre Adresse>/app` öffnen, als `admin` anmelden, Passwort ändern und die Zwei-Faktor-Anmeldung einrichten.

## 4. Netzwerk begrenzen

Nur der Dienst `proxy` hat einen Port nach außen. `backend` und `worker` dürfen über das Netz `egress` ausgehende Verbindungen aufbauen. Begrenzen Sie diese an der Firewall des Servers auf Domänencontroller (636 oder 389), Mailserver (587 oder 465) und DNS. `clamav` lädt Signaturen über ein eigenes Netz.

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
sh scripts/restore.sh backups/linkprotect-0.3.0-JJJJMMTTTHHMMSSZ.tar.gpg
```

Beispiel für ein tägliches Backup per Cron, mit Löschung nach 30 Tagen:

```sh
15 2 * * * cd /opt/VAMIREO.linkprotect && sh scripts/backup.sh >/dev/null && find backups -name 'linkprotect-*.tar.gpg' -mtime +30 -delete
```

Kopieren Sie die Dateien zusätzlich auf ein anderes System. **Neuer Server:** Repository in derselben Version holen, `secrets/backup.pass` zurücklegen, `docker compose build` ist nicht nötig, `sh scripts/restore.sh DATEI` genügt; `.env` kommt aus dem Backup. Gemessene Dauer mit kleinem Testbestand und vorhandenem Build-Zwischenspeicher: unter 30 Sekunden.

## 7. Update

```sh
sh scripts/update.sh v0.3.0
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

1. PMG-Anbindung abschalten und prüfen, dass wieder die bisherige Defang-Regel greift.
2. `sh scripts/uninstall.sh` entfernt Container und Images und behält die Daten.
3. `sh scripts/uninstall.sh --daten` löscht zusätzlich die Datenbank. Danach funktionieren geschützte Links in bereits zugestellten E-Mails nicht mehr.

## 9. Gateway-Registrierung testen

`pmg/register-test.pl` mit `LinkProtect.pm` nur auf einem **Testsystem** verwenden. Benötigt werden `HTTP::Tiny`, `JSON::PP` und ein TLS-Modul. Legen Sie `/etc/pmg/linkprotect.json` (nur für root lesbar) mit `public_url` und `gateway_key` aus `.env` an.

```sh
printf '%s\n' 'https://example.org/' | perl pmg/register-test.pl /etc/pmg/linkprotect.json
```

Die Ausgabe ist die Portaladresse. Ohne Schlüssel oder bei einem TLS- oder API-Fehler gibt es keine Ersatzadresse; der Link muss dann entschärft werden. **Ersetzen Sie die produktive `Defang.pm` nicht.**
