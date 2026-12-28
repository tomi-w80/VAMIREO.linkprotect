# Offene Entscheidungen

| Nr. | Frage | Vorschlag oder derzeitiger Stand |
|---|---|---|
| LP-OE01 | Unter welcher HTTPS-Adresse läuft die Anwendung? Sie muss vom Mail-Gateway und von allen Geräten erreichbar sein. | **entschieden:** Jede Installation legt ihre Adresse selbst fest (`PUBLIC_URL`), im Repository steht keine. Eine spätere Änderung macht zugestellte Links ungültig |
| LP-OE02 | Ist Violett `#51416f` die endgültige Navigationsfarbe? | ja; danach in VAMIREO.sys, Abschnitt 16.2 eintragen |
| LP-OE03 | Wie lange sollen Links und Protokolle bestehen? | Vorgabe: Links 7 Tage, Freigaben höchstens 30 Tage, Protokolle 24 Monate. Beim Auftraggeber werden Links auf 30 Tage gestellt; die übrigen Fristen sind noch zu bestätigen |
| LP-OE04 | Dürfen Prüfungen ohne Anmeldung angefordert werden? | ja, so umgesetzt; benachrichtigt wird nur, wer angemeldet anfragt |
| LP-OE05 | Genügt eine Domain-Freigabe ohne Einzelprüfung? | ja, für ausgewählte exakte Domains; Sperren haben Vorrang |
| LP-OE06 | Welche Quelle für Sperrlisten, wie oft und mit welcher Lizenz? | Import von Hand ist möglich; automatischer Abruf bräuchte eine Entscheidung |
| LP-OE07 | Wann kommt der zentrale Anmeldedienst? | siehe TA-OE-11 in VAMIREO.sys |
| LP-OE08 | Wie wird die Gateway-Erweiterung abgenommen? | beantwortet: eigene Defang-Aktion in PMG 9.1, kein Testsystem. Vorschlag: Pilot mit einem Postfach nach Installationsanleitung, Abschnitt 9; Freigabe offen |
| LP-OE09 | Werden die Abweichungen A-01 bis A-03 freigegeben? | **entschieden am 28.12.2026:** A-01 nicht notwendig, A-02 und A-03 bleiben vorerst so |
| LP-OE10 | Was geschieht mit Konten ausgeschiedener Personen? | bisher nur Deaktivierung; Löschen oder Anonymisieren wäre zu ergänzen |
