# Architektur

Stand 0.4.6. Grundlage sind VAMIREO.sys (Fassung 1.3) und die Grundausstattung aus VAMIREO.recruiting.

## 1. Dienste

| Dienst | Aufgabe | Netze |
|---|---|---|
| `proxy` | nginx: Portal, Anwendung, Weiterleitung an die API; einziger Port nach außen | internal, edge |
| `backend` | FastAPI: API, Migration beim Start | internal, egress |
| `worker` | Celery: E-Mail-Versand, Löschung | internal, egress |
| `scheduler` | Celery Beat: Zeitplan | internal |
| `db` | PostgreSQL 17 | internal |
| `redis` | Warteschlange, ohne dauerhafte Daten | internal |
| `clamav` | Prüfung hochgeladener Bilder | internal, av_updates |

`egress` ist für Domänencontroller und Mailserver nötig, deren Adressen in der Oberfläche gepflegt werden. Die Begrenzung auf diese Ziele erfolgt an der Firewall des Servers.

Stack: Python 3.12, FastAPI, Pydantic 2, SQLAlchemy 2, Alembic, React 19, TypeScript, Vite, TanStack Query.

## 2. Weg eines Links

1. Das Mail-Gateway registriert alle Links einer E-Mail mit eigenem Schlüssel über TLS in einer Anfrage (höchstens 200).
2. Das Backend prüft jede Adresse, verschlüsselt sie mit Fernet und speichert eine Prüfsumme (HMAC) zum Wiedererkennen gleicher Adressen.
3. Es gibt eine Portaladresse mit zufälliger Kennung und HMAC-Signatur zurück. Die Kennung steht nach `#` und erreicht dadurch weder Server-Logs noch die Zielseite.
4. Das Portal fragt den Status per POST ab. Das Ziel wird nie geladen.
5. Beim Öffnen entscheidet das Backend erneut. Nur dann erhält der Browser die Adresse.

**Reihenfolge der Entscheidung:** Sperre (Einzelentscheidung oder Regel), dann unverschlüsseltes Ziel gesperrt, dann Freigabe (Einzelentscheidung oder Regel), sonst gesperrt bis zur Prüfung. Freigaben sind immer befristet und werden zum Zeitpunkt des Klicks geprüft. Einzelentscheidungen gelten für die genaue Adresse in allen E-Mails.

## 3. Sicherheitsgrenzen

- Eine Portaladresse ist ein befristeter Zugang zu **genau einem Link**, kein Login. Wer die E-Mail weiterleitet, gibt diesen Zugang weiter.
- Abgelehnt werden andere Protokolle als HTTP(S), Zugangsdaten in der Adresse, IP-Adressen, Sonderports, Backslashes und erkennbar lokale Namen. Dafür antwortet das Backend mit `null`, und das Gateway entschärft den Link.
- Es gibt keinen serverseitigen Abruf von Zielen und damit kein SSRF-Risiko durch einen Scanner. Weiterleitungen und spätere Änderungen der Zielseite erkennt die Anwendung nicht.
- `TRUSTED_PROXY` legt fest, von wem die Client-Adresse übernommen wird. Sie dient nur der Anmeldebremse und wird als Prüfsumme gespeichert.

## 4. Erweiterung im Mail-Gateway

| Datei | Aufgabe |
|---|---|
| `PMG/RuleDB/Defang.pm` | Hülle um die vorhandene Aktion; bisherige Modi laufen unverändert im Original |
| `PMG/LinkProtect.pm` | Mailteile lesen und schreiben, Zeichensätze, Registrierung |
| `PMG/LinkProtect/Rewrite.pm` | Links in Text, HTML und CSS finden und ersetzen, ohne Netz und ohne Abhängigkeit vom Gateway |

- **Zwei Durchläufe:** Der erste sammelt alle Links für eine gemeinsame Anfrage, der zweite schreibt um. Er kennt nur zwei Ergebnisse: Portaladresse oder entschärft.
- **HTML wird neu geschrieben:** Attribute, die etwas laden oder aufrufen, bleiben nur, wenn sie nachweislich harmlos sind. Bedingte Kommentare für Outlook werden wie Inhalt behandelt.
- **Zeichensätze:** Unlesbare oder unbekannte Zeichensätze beenden den Schutz nicht; Adressen bestehen aus ASCII-Zeichen und werden trotzdem gefunden.
- **Antworten des Portals** gelten nur, wenn sie genau dem Muster der eigenen Portaladresse entsprechen.
- **Zeitgrenzen:** 5 Sekunden je Anfrage, 15 je E-Mail, nach einem Fehler 60 Sekunden Pause.
- **Mehrere Empfänger:** Trennt eine frühere Regel die Empfänger, wird jede Fassung der E-Mail bearbeitet.

## 5. Anmeldung

- **Lokal:** Argon2id, TOTP, zehn Einmal-Codes. Vor Abschluss aller Schritte gibt es keinerlei Rechte.
- **LDAP:** LDAPS oder STARTTLS mit erzwungener Zertifikatsprüfung, eine Zugangsgruppe, Zuordnung über `objectGUID`, Nachprüfung nach 15 Minuten. Der AD-Client stammt aus recruiting.
- **Kerberos:** nur AES, Keytab als Docker-Secret, Replay-Schutz in der Datenbank, danach dieselben AD-Prüfungen.
- **Sitzungen:** Cookie `Secure`, `HttpOnly`, `SameSite=Strict`, CSRF-Kennung, Prüfung der Herkunft. Regelmäßige Hintergrundabfragen verlängern die Sitzung nicht.
- **Rechte:** Jeder Endpunkt nennt genau ein Recht. `test_policy.py` schlägt fehl, wenn eines fehlt.

## 6. E-Mail

`queue_mail()` legt Nachrichten in der Datenbank ab, in derselben Transaktion wie der Vorgang. Der Worker reserviert sie befristet und versendet sie. Bricht er ab, übernimmt ein späterer Lauf. E-Mails sind reiner Text. Verbindungen nutzen STARTTLS oder TLS mit Zertifikatsprüfung. Unverschlüsselt ist nur ein bestätigtes internes Relay ohne Anmeldung (Abweichung A-04); auf STARTTLS folgt nie ein stiller Rückfall.

## 7. Oberfläche

Portal und Anwendung sind zwei getrennte Einstiege (`/` und `/app/`), damit das Portal ohne Programmteile der Verwaltung auskommt. Navigation, Seiten und Hilfeverweise stehen je in einer zentralen Datei (`shell/nav.ts`, `pages.tsx`, `help.ts`). Der Service Worker speichert nur Programmdateien.

## 8. Farben

| Verwendung | Farbe | Kontrast zu Weiß |
|---|---|---|
| Navigation | Violett `#51416f` | 8,99 : 1 |
| Navigation, aktive Seite | `#332645` | 13,96 : 1 |
| Kopfzeile | `#20252b` | 15,43 : 1 |
| Akzent hell / dunkel | `#00646b` / `#8ddadd` | siehe Test |
| Diagramme hell / dunkel | `#0069b4` / `#5aa2e6` | siehe Test |

Violett ist unter den in VAMIREO.sys vergebenen Farben noch frei. Die Bestätigung steht aus (LP-OE02). `tokens.test.ts` prüft alle Farbpaare.

## 9. Abweichungen von SOLL-Vorgaben und Ergänzungen

- **TA-H08:** keine Bildschirmfotos im Handbuch, weil sich die Oberfläche noch ändert. Nachholen vor der Abnahme.
- **TA-P07 (KANN):** Zwei-Faktor-Anmeldung ist für alle lokalen Konten Pflicht. Das hält die Regeln einfach, und fachliche Konten kommen in der Regel aus dem AD.
- **Eine Rolle je Konto:** VAMIREO.sys trennt Sys- und Fachrollen. Hier besitzt ein Konto genau eine Rolle, damit eine Vermischung technisch ausgeschlossen ist.
- **Windows-Anmeldung** ist ein eigener Menüpunkt unter „Anbindungen“ statt Teil der LDAP-Seite.

Abweichungen von MUSS-Vorgaben stehen zur Freigabe im [Pflichtenheft](PFLICHTENHEFT_VAMIREO_linkprotect.md).
