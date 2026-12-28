# Installation – isolierter Pilot (0.2.0 – Teilausbau)

**Kein Produktivbetrieb.** Lokale Webadministration für Testkonten; kein produktiv erprobter PMG-Rewrite. Nutze eine Test-VM, ausschließlich fiktive Links, und einen Reverse Proxy mit TLS. Datenbank und API niemals direkt veröffentlichen.

```sh
git clone -b develop/phase-2-sys https://github.com/tomi-w80/VAMIREO.linkprotect.git
cd VAMIREO.linkprotect
./scripts/init-env.sh
# PUBLIC_URL auf die eigene HTTPS-Testadresse setzen;
# HTTP_PORT bei Konflikten ändern. .env privat halten.
docker compose up -d --build
docker compose ps
curl --fail http://127.0.0.1:8490/api/health
```

Der vorhandene Reverse Proxy muss die HTTPS-Testadresse auf HTTP_PORT weiterleiten. Kein öffentlicher Direktzugriff auf Port 8490, Backend oder DB. Kein Logging von Linktoken, Query, POST-Inhalten, Gateway-Schlüsseln; am äußeren Proxy ebenfalls entsprechende Konfiguration prüfen. Rate-Limits sind im nginx-Pilot pro tatsächlich sichtbarer IP; hinter dem Reverse Proxy teilen sich Anfragen ggf. einen Bucket. Vor Produktion vertrauenswürdige Proxy-IP-Liste und Lasttest einrichten. Nur eigene Testclients zulassen.

## Lokale Sys-Anmeldung und Organisationslogo testen

Nach erfolgreichem Containerstart:

```sh
./scripts/create-admin.sh
```

Der Befehl erzeugt einmalig ein lokales Konto `admin` und zeigt das zufällige Startpasswort im Terminal. Nicht protokollieren oder weitergeben. Öffne die HTTPS-Testadresse mit Pfad `/app`. Ändere das Passwort, richte TOTP ein und bewahre die einmaligen Wiederherstellungscodes geschützt auf. Das Konto erhält ausschließlich Sys-Rechte; für die Linkprüfung ein separates Testkonto erstellen und die Rolle Linkprüfung explizit zuweisen.

ClamAV lädt seine Signaturen über ein eigenes Update-Netz. Erst nach erfolgreichem Scan ist ein Logo-Upload möglich. Ist der Scanner noch nicht bereit oder schlägt der Scan fehl, bleibt das vorhandene Logo erhalten. Nur eigene harmlose Testbilder verwenden. Ein tatsächlicher Compose-Lauf mit Scanner muss noch verifiziert werden.

## AD-Anbindung (isolierter Test)

Der Standard-Stack hat für das Backend kein Egress-Netz. Für einen **vertrauenswürdigen** Domänencontroller kann das optionale Compose-Overlay aktiviert werden:

```sh
docker compose -f compose.yaml -f compose.ldap.yaml up -d --build
```

Der zusätzliche Bridge-Netzanschluss ermöglicht ausgehende Verbindungen. Am Docker-Host mit der Netzwerk-/Firewall-Konfiguration **auf den internen AD-Server und notwendige DNS-Auflösung begrenzen**. Keine zusätzlichen Ports veröffentlichen; keine Verbindungen zu untrusted Verzeichnissen. Das Overlay wird nur bewusst hinzugefügt.

1. Lokales Sys-Konto behalten und anmelden. Erreichbarkeit und korrekte DNS-Auflösung des Domänencontrollers sicherstellen.
2. Unter Sys → Anbindungen → AD / LDAP den FQDN eintragen und LDAPS (636) oder STARTTLS (389) wählen.
3. Base-DN, Bind-DN eines separaten Dienstkontos ausschließlich mit Leserechten und Bind-Passwort eintragen. Das Passwort kann später geändert oder bei deaktivierter Konfiguration gelöscht werden. Optional die vertrauenswürdige eigene CA als PEM eintragen. Die Zertifikats-/Hostnameprüfung ist nicht abschaltbar.
4. Genau einen Gruppen-DN eintragen, z. B. eine eigens angelegte Gruppe für linkprotect. Verschachtelte AD-Mitgliedschaften werden aufgelöst.
5. „Verbindung testen“ prüft TLS, Bind, Base-DN und Gruppe ohne Speichern. Danach AD-Anmeldung aktivieren und speichern.
6. Mit einem fiktiven Testkonto aus der Gruppe anmelden. Das Konto erhält zunächst keine Rechte; Sys weist explizit nur fachliche Rechte zu. Teste auch ein Nichtmitglied, ein gesperrtes Konto, einen falsch ausgestellten Servernamen und die Trennung von lokalem und AD-Zugang. Änderungen der Konfiguration widerrufen alle AD-Sitzungen beim nächsten Zugriff.

Der Test im echten Kunden-AD ist noch ausstehend. Die neue CI nutzt ausschließlich eine fiktive Samba-Domäne; keine echten Verzeichnisdaten oder Passwörter einchecken. Kerberos/SSO wird in diesem Stand noch nicht angeboten.

## Registrierung testen

Die CLI `pmg/register-test.pl` mit `LinkProtect.pm` auf einem **Testsystem** verwenden. Benötigt HTTP::Tiny, JSON::PP, TLS-Backend und gültige vertrauenswürdige CA. /etc/pmg/linkprotect.json root-lesbar (0600) mit `public_url` und `gateway_key` aus .env anlegen, niemals einchecken. Beispielsweise:

```sh
printf '%s\n' 'https://example.org/' | perl pmg/register-test.pl /etc/pmg/linkprotect.json
```

Ausgabe ist die Portaladresse. Im Testbrowser öffnen; sie sollte „Externer Link angehalten“ anzeigen. Ohne Schlüssel oder bei TLS-/API-Fehlern kein Rewrite. Die produktive `Defang.pm` NICHT ersetzen: es handelt sich nur um einen Adaptertest. MIME-Rewriting, Behandlung von HTML und bare Domains, sichere Fallbacks sowie Tests mit dem tatsächlichen PMG 9.1 folgen.

## Abschalten

`docker compose down` stoppt den Teststack und behält Datenvolume. Kein `-v` bei zu erhaltenden Daten. PMG bleibt unberührt. Keine regulären Updates, kein produktives Backup/Restore in diesem Stand. .env enthält Schlüssel; Verlust des URL-Schlüssels macht gespeicherte Ziele unlesbar. Bevor reale Daten verwendet werden, verschlüsseltes Backup einschließlich Schlüssel und Wiederherstellung testen.
