# Arbeitsregeln VAMIREO.linkprotect

Verbindlich ist die jeweils gültige [VAMIREO.sys-Anforderungsdatei](https://github.com/tomi-w80/VAMIREO.sys/blob/main/TECHNISCHE_ANFORDERUNGEN_VAMIREO.md), keine Kopie. Alle MUSS-Anforderungen sind vor Abnahme nachzuweisen. Abweichungen im Pflichtenheft begründen und freigeben lassen, SOLL-Abweichungen in Architektur dokumentieren. Referenz für die Grundausstattung: tomi-w80/VAMIREO.recruiting; wiederverwendbare Bestandteile prüfen und fachfremde Logik nicht übernehmen.

Deutsch in Oberfläche und Dokumentation, englischer Code. Keine Geheimnisse, echten Personen-, Mail- oder Ziel-URLs in Code, Tests oder Logs. Kein stiller Funktionsplatzhalter. Rechte serverseitig, Sys strikt getrennt von Fachrechten, Administration nur lokal mit verpflichtender 2FA. Keine externen Laufzeitdienste. Unbekannte Links sperren; Weiterleitung nur nach serverseitiger Entscheidung und expliziter Benutzeraktion. PMG-Fehler müssen zu Defang führen, nicht zu unveränderten Links.

Arbeitszweig, PR nach main erst freigabebereit bei grüner CI, Tag erst nach Abnahme. VERSION und CHANGELOG.md, Anforderungsmatrix, Testreport, Handbücher im selben Commit fortschreiben. Keine nicht ausgeführten Tests als bestanden ausgeben.
