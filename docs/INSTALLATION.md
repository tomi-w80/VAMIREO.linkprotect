# Installation – isolierter Pilot (0.1.0)

**Kein Produktivbetrieb.** Keine Webadministration und kein produktiv erprobter PMG-Rewrite. Nutze eine Test-VM, ausschließlich fiktive Links, und einen Reverse Proxy mit TLS. Datenbank und API niemals direkt veröffentlichen.

```sh
git clone -b develop/phase-1-linkportal https://github.com/tomi-w80/VAMIREO.linkprotect.git
cd VAMIREO.linkprotect
./scripts/init-env.sh
# PUBLIC_URL auf die eigene HTTPS-Testadresse setzen;
# HTTP_PORT bei Konflikten ändern. .env privat halten.
docker compose up -d --build
docker compose ps
curl --fail http://127.0.0.1:8490/api/health
```

Der vorhandene Reverse Proxy muss die HTTPS-Testadresse auf HTTP_PORT weiterleiten. Kein öffentlicher Direktzugriff auf Port 8490, Backend oder DB. Kein Logging von Linktoken, Query, POST-Inhalten, Gateway-Schlüsseln; am äußeren Proxy ebenfalls entsprechende Konfiguration prüfen. Rate-Limits sind im nginx-Pilot pro tatsächlich sichtbarer IP; hinter dem Reverse Proxy teilen sich Anfragen ggf. einen Bucket. Vor Produktion vertrauenswürdige Proxy-IP-Liste und Lasttest einrichten. Nur eigene Testclients zulassen.

## Registrierung testen

Die CLI `pmg/register-test.pl` mit `LinkProtect.pm` auf einem **Testsystem** verwenden. Benötigt HTTP::Tiny, JSON::PP, TLS-Backend und gültige vertrauenswürdige CA. /etc/pmg/linkprotect.json root-lesbar (0600) mit `public_url` und `gateway_key` aus .env anlegen, niemals einchecken. Beispielsweise:

```sh
printf '%s\n' 'https://example.org/' | perl pmg/register-test.pl /etc/pmg/linkprotect.json
```

Ausgabe ist die Portaladresse. Im Testbrowser öffnen; sie sollte „Externer Link angehalten“ anzeigen. Ohne Schlüssel oder bei TLS-/API-Fehlern kein Rewrite. Die produktive `Defang.pm` NICHT ersetzen: es handelt sich nur um einen Adaptertest. MIME-Rewriting, Behandlung von HTML und bare Domains, sichere Fallbacks sowie Tests mit dem tatsächlichen PMG 9.1 folgen.

## Abschalten

`docker compose down` stoppt den Teststack und behält Datenvolume. Kein `-v` bei zu erhaltenden Daten. PMG bleibt unberührt. Keine regulären Updates, kein produktives Backup/Restore in diesem Stand. .env enthält Schlüssel; Verlust des URL-Schlüssels macht gespeicherte Ziele unlesbar. Bevor reale Daten verwendet werden, verschlüsseltes Backup einschließlich Schlüssel und Wiederherstellung testen.
