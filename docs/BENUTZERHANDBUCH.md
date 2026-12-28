# Benutzerhandbuch VAMIREO.linkprotect

Links in E-Mails von außen führen zuerst auf eine Seite Ihrer Organisation. Dort sehen Sie, wohin der Link führt und ob er freigegeben ist. Unbekannte Links bleiben gesperrt, bis Ihre IT sie geprüft hat.

## 1. Einen geschützten Link öffnen

### 1.1 Was die Seite zeigt

Klicken Sie wie gewohnt auf den Link in der E-Mail. Die Seite nennt die **Ziel-Domain** und den **Freigabestatus**. Die Domain lässt sich dort nicht anklicken.

Schon in der E-Mail erkennen Sie das Ziel: Neben dem Link oder beim Zeigen mit der Maus steht zum Beispiel `example[.]org`. Die Klammern verhindern, dass Ihr E-Mail-Programm daraus wieder einen direkten Link macht. Lässt sich ein Link gar nicht anklicken und beginnt mit `hxxps://`, wurde er vorsichtshalber entschärft. Wenn Sie ihn brauchen, wenden Sie sich an Ihre IT.

| Status | Bedeutung | Was Sie tun können |
|---|---|---|
| Prüfung erforderlich | Der Link ist noch nicht freigegeben. | Prüfung anfordern oder abbrechen |
| Freigabe ausstehend | Die Prüfung ist angefordert. | Später erneut nachsehen |
| Freigegeben | Die IT hat den Link freigegeben. | Bewusst öffnen |
| Gesperrt | Der Link darf nicht geöffnet werden. | Seite schließen |

Die Zielseite wird dabei nicht geladen. Der Absender erfährt nicht, dass Sie geklickt haben.

### 1.2 Prüfung anfordern

Wählen Sie „Prüfung bei der IT anfordern“. Sie müssen dafür nicht angemeldet sein. Möchten Sie über die Entscheidung benachrichtigt werden, melden Sie sich vorher in VAMIREO.linkprotect an und fordern Sie die Prüfung dann an.

### 1.3 Einen freigegebenen Link öffnen

1. Prüfen Sie, ob die Ziel-Domain zu dem passt, was Sie erwarten.
2. Setzen Sie das Häkchen zur Bestätigung.
3. Wählen Sie „Externe Seite öffnen“.

Eine Freigabe ist keine Garantie. Webseiten können sich nach der Prüfung ändern. Geben Sie auf unbekannten Seiten nie Passwörter oder vertrauliche Daten ein.

### 1.4 Wenn ein Link nicht mehr verfügbar ist

Geschützte Links gelten nur für eine begrenzte Zeit, in der Voreinstellung sieben Tage nach Eingang der E-Mail. Danach meldet die Seite „Link nicht verfügbar“. Bitten Sie den Absender dann um eine neue E-Mail. Verdächtige E-Mails melden Sie bitte immer Ihrer IT.

## 2. Anmelden

Die Anwendung erreichen Sie unter der Adresse Ihrer Organisation mit dem Zusatz `/app`. Zum Öffnen geschützter Links ist keine Anmeldung nötig.

### 2.1 Mit dem Windows-Konto

Verwenden Sie Ihren Windows-Benutzernamen und Ihr Windows-Passwort. Wenn Ihre IT es eingerichtet hat, genügt am Domänen-PC oder Terminalserver die Schaltfläche „Mit Windows-Anmeldung anmelden“. Ihr Passwort ändern Sie weiterhin in Windows.

Neue Konten haben zunächst keine besonderen Rechte. „Meine Anfragen“, Ihre Einstellungen und dieses Handbuch stehen Ihnen immer offen.

### 2.2 Mit einem lokalen Konto

Lokale Konten sind vor allem für die Administration gedacht. Bei der ersten Anmeldung

1. ändern Sie das Startpasswort (mindestens 12 Zeichen, nicht nur der Name der Organisation mit einer Zahl),
2. richten Sie eine Authenticator-App auf dem Smartphone ein,
3. bewahren Sie die zehn Wiederherstellungscodes getrennt vom Passwort auf.

Danach fragt jede Anmeldung zusätzlich nach dem Einmalcode aus der App. Ohne Smartphone hilft ein Wiederherstellungscode; jeder gilt nur einmal.

### 2.3 Abmelden

Das Profilbild oben rechts öffnet das Menü mit „Abmelden“. Ohne Aktivität endet die Sitzung von selbst, in der Voreinstellung nach 30 Minuten.

## 3. Meine Anfragen

Hier stehen die Prüfungen, die Sie angemeldet angefordert haben, mit ihrem aktuellen Status. Ist ein Link freigegeben, kommen Sie von hier zurück zur Linkseite. Einträge verschwinden, sobald der geschützte Link abläuft.

## 4. Kopfzeile und Navigation

- **Glocke:** neue Benachrichtigungen. Ein Klick führt zum Vorgang; „Alle als gelesen markieren“ setzt den Zähler zurück.
- **Zahnrad:** Ihre Benutzereinstellungen.
- **Profilbild:** Name, Anmeldeart, Info und Handbuch, Abmelden.
- **Navigation links:** Gruppen lassen sich auf- und zuklappen, die ganze Leiste lässt sich einklappen. Auf dem Smartphone öffnet das Menü-Symbol oben links die Navigation.
- **Fragezeichen** neben einer Überschrift: öffnet den passenden Abschnitt im Handbuch.

Weitere VAMIREO-Anwendungen Ihrer Organisation finden Sie unten in der Navigation. Sie öffnen sich in einem neuen Tab.

## 5. Benutzereinstellungen

- **Profilbild:** PNG, JPEG oder WebP bis 1 MB. Andere angemeldete Personen können es sehen.
- **Darstellung:** hell, dunkel oder wie das Gerät.
- **Benachrichtigungen per E-Mail:** je Art ein- oder ausschalten. In der Anwendung erscheinen sie immer. Neue Freigabeanfragen kann Ihre Organisation stattdessen an eine gemeinsame Adresse senden; die Auswahl ist dann gesperrt.
- **Passwort und Zwei-Faktor-Anmeldung:** nur bei lokalen Konten. Dort können Sie auch neue Wiederherstellungscodes erzeugen oder auf ein neues Smartphone umstellen.

## 6. Links prüfen

Dieser Abschnitt gilt für Personen mit der Rolle „Linkprüfung“ oder einer eigenen Rolle mit fachlichen Rechten.

### 6.1 Übersicht

Die Kacheln zeigen offene Anfragen, freigegebene, gesperrte und noch nicht freigegebene Links sowie Freigaben, die in den nächsten drei Tagen enden.

### 6.2 Links

Die Liste zeigt alle geschützten Links mit ihrer Domain. Nach Status und Domain lässt sie sich filtern. „Prüfen“ öffnet einen Link:

1. „Vollständige Adresse anzeigen“ zeigt die Zieladresse im Klartext. Sie ist nicht anklickbar, und das Ansehen wird protokolliert. „Adresse kopieren“ übernimmt sie in die Zwischenablage. Eine kopierte Adresse führt am Portal vorbei direkt zum Ziel; öffnen Sie sie nur in einer dafür vorgesehenen Umgebung.
2. Beurteilen Sie die Adresse. Die Anwendung ruft das Ziel nie auf und fragt keine externen Prüfdienste.
3. Wählen Sie „Freigeben“ mit einer Dauer in Tagen oder „Sperren“.

Die Entscheidung gilt für **genau diese Adresse in allen E-Mails**, auch in künftigen. Eine Freigabe endet nach der gewählten Zeit von selbst, eine Sperre gilt unbefristet. Links ohne Verschlüsselung (`http://`) lassen sich nicht freigeben. Wer angemeldet angefragt hat, wird über die Entscheidung benachrichtigt.

### 6.3 Freigaben

Diese Liste zeigt alle Einzelentscheidungen mit Ablauf, Notiz und Person. „Widerrufen“ hebt eine Entscheidung sofort auf. Der Link gilt dann wieder als nicht freigegeben.

### 6.4 Regeln

Eine Regel gilt für **genau eine Domain**, nicht für Unterdomains: Eine Regel für `example.org` wirkt nicht auf `www.example.org`.

- **Sperren:** Alle Links zu dieser Domain sind gesperrt. Eine Sperre hat immer Vorrang vor einer Freigabe.
- **Freigeben:** Alle verschlüsselten Links zu dieser Domain sind freigegeben. Nutzen Sie das nur für Domains, denen Sie vollständig vertrauen, und nie für Dienste, bei denen beliebige Personen Inhalte veröffentlichen.

Regeln können befristet sein. „Sperrliste importieren“ übernimmt bis zu 5.000 Domains auf einmal, eine je Zeile oder im hosts-Format. Bestehende Regeln bleiben dabei unverändert.

### 6.5 Statistik

Die Diagramme zeigen reine Anzahlen je Tag. Es gibt keine Auswertung nach Personen. Mit den Pfeiltasten springen Sie von Tag zu Tag; „Werte als Tabelle“ zeigt dieselben Zahlen als Text.

### 6.6 Protokoll

Das fachliche Protokoll zeigt, wer Links geprüft, freigegeben oder gesperrt und Regeln geändert hat. Zieladressen stehen nie im Protokoll. Einträge lassen sich nicht ändern.

## 7. Als App installieren

- **Windows und macOS (Edge, Chrome):** Profilmenü, dann „Als App installieren“, oder das Symbol in der Adresszeile.
- **Android (Chrome):** Profilmenü, dann „Als App installieren“, oder im Browsermenü „App installieren“.
- **iPhone und iPad (Safari):** „Teilen“, dann „Zum Home-Bildschirm“.

Die App braucht eine Verbindung zum Server. Ohne Verbindung erscheint der Hinweis „Keine Verbindung“. Auf dem Gerät werden keine Linkdaten gespeichert.

## 8. Häufige Fragen

### 8.1 Warum sehen alle Links in meinen E-Mails anders aus?

Links in E-Mails von außen werden beim Eingang durch eine Adresse Ihrer Organisation ersetzt. So kann die IT gefährliche Seiten auch dann noch sperren, wenn die E-Mail schon zugestellt ist.

### 8.2 Kann jemand sehen, welche Links ich öffne?

Gezählt wird nur, wie oft freigegebene Links geöffnet werden, ohne Namen. Nur wenn Sie angemeldet eine Prüfung anfordern, wird Ihr Name zu dieser Anfrage gespeichert. Er wird mit dem Link gelöscht; im Protokoll bleibt der Vorgang bis zum Ende der eingestellten Frist.

### 8.3 Ich habe eine E-Mail mit geschütztem Link weitergeleitet. Funktioniert er dort?

Wer den Link hat und die Seite erreichen kann, sieht denselben Status. Leiten Sie solche E-Mails nur weiter, wenn die andere Person den Link wirklich braucht.
