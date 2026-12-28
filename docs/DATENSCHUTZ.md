# Datenschutzdokumentation

Beitrag zum Verarbeitungsverzeichnis, technische und organisatorische Maßnahmen (TOM) und Löschkonzept (TA-X06). Stand 0.4.6. Entwurf; Rechtsgrundlage, Fristen und Beteiligung der Mitarbeitervertretung legt der Verantwortliche fest.

## 1. Verarbeitung

- **Zweck:** Schutz vor schädlichen Links in eingehenden E-Mails.
- **Betroffene:** Mitarbeitende, die E-Mails erhalten; Personen, die Links prüfen oder die Anwendung verwalten.
- **Empfänger:** keine. Es gibt keine Übermittlung an Prüfdienste oder in Drittländer. Der eigene Mailserver erhält Benachrichtigungen.

| Daten | Inhalt | Löschung |
|---|---|---|
| Geschützter Link | Domain, verschlüsselte Zieladresse, Zeitpunkt, Zahl der Öffnungen; **kein** Mailtext, Absender oder Empfänger | nach Linkdauer (Vorgabe 7 Tage) |
| Anfrage | Zuordnung Link zu angemeldeter Person; ohne Anmeldung keine Person | mit dem Link |
| Entscheidung | Prüfsumme der Adresse, Domain, Ergebnis, Notiz, prüfende Person | Freigabe bei Ablauf; Sperre bis zum Widerruf |
| Konto | Name, Benutzername, E-Mail-Adresse, Rolle, letzte Anmeldung, freiwilliges Profilbild | durch die Administration deaktivierbar; siehe Abschnitt 4 |
| Sitzung | Prüfsumme der Kennung, Fristen | bei Ablauf |
| Benachrichtigung | Text mit Domain, gelesen am | gelesene nach 90 Tagen |
| Versandprotokoll | Empfänger, Betreff, Text, Status | nach 90 Tagen |
| Protokolle | Person, Zeitpunkt, Vorgang; fachlich nur die Kennung des Links | nach 24 Monaten |
| Statistik | Anzahl je Tag ohne Personenbezug | keine |

Zieladressen können personenbezogene Bestandteile enthalten, zum Beispiel Kennungen in Links zum Zurücksetzen von Passwörtern. Sie werden deshalb verschlüsselt gespeichert und nur auf ausdrücklichen, protokollierten Abruf angezeigt.

## 2. Technische und organisatorische Maßnahmen

- **Zugang:** AD-Anmeldung über eine Zugangsgruppe; lokale Konten mit Argon2id und verpflichtender Zwei-Faktor-Anmeldung; Begrenzung der Anmeldeversuche.
- **Zugriff:** Rechteprüfung auf dem Server für jeden Endpunkt; Administration ohne Einsicht in Links; Linkprüfung ohne Sys-Rechte.
- **Verschlüsselung:** TLS am HTTPS-Proxy, zum AD und zum Mailserver; Zieladressen, Zugangsdaten und Zwei-Faktor-Geheimnisse verschlüsselt in der Datenbank, Schlüssel nur in `.env`; Backups mit AES-256.
- **Datensparsamkeit:** technische Logs ohne Namen, Adressen und Links; die Linkkennung steht im Adressteil nach `#` und erreicht keine Server-Logs.
- **Nachvollziehbarkeit:** Protokolle lassen sich nur ergänzen, durchgesetzt durch die Datenbank.
- **Verfügbarkeit:** verschlüsselte Backups mit geprüfter Wiederherstellung.

## 3. Risiken und Bewertung

Die Anwendung könnte zeigen, welche Domains in E-Mails vorkommen, aber nicht, an wen sie gingen. Öffnungen werden ohne Person gezählt. Eine Leistungs- oder Verhaltenskontrolle ist nicht vorgesehen. Bilder von fremden Servern bleiben in E-Mails in der Voreinstellung erhalten. Lädt das E-Mail-Programm sie, erfährt der fremde Server IP-Adresse und Zeitpunkt des Öffnens, wie bei E-Mails ohne linkprotect. Das Gateway kann diese Bilder entfernen (`remote_images`). Ob eine Datenschutz-Folgenabschätzung nötig ist, entscheidet der Verantwortliche.

## 4. Offene Punkte

- Konten lassen sich deaktivieren, aber noch nicht löschen oder anonymisieren. Für ausgeschiedene Personen ist eine Regel nötig.
- Die Fristen sind Vorschläge (LP-OE03) und noch nicht freigegeben.
- Backups enthalten gelöschte Daten bis zu ihrer eigenen Löschung.
