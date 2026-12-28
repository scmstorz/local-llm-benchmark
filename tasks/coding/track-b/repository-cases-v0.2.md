# Drei neue Coding-Aufgaben für den Harness-Vergleich

Stand 27. Dezember 2026 · [Paket und Prüfsummen](repository-cases-v0.2.json) · [Technische Vorprüfung](../../../reports/coding/repository-diagnostics-v0.5.md)

In der [vorigen Runde](../../../reports/coding/coding-harness-comparison-v0.4.md) scheiterte nur eine Lösung trotz bestandener öffentlicher Tests an den verdeckten Tests. Diesmal soll ein Modell auch nach einem grünen Testlauf Anlass haben, die Spezifikation und das Zusammenspiel mehrerer Funktionen zu prüfen. Ob diese Aufgaben die stärkeren Modelle tatsächlich besser unterscheiden, ist offen.

| Auftrag | Was leicht übersehen wird | Öffentliche Tests | Verdeckte Tests |
|---|---|---:|---:|
| [Zwei Änderungen im Texteditor zusammenführen](../dev/review-merge/TASK.md) | Beide Seiten beziehen sich auf das Original. Emoji verschieben die Positionen anders als einfache Buchstaben. Beim Einfügen am Rand verhalten sich Cursor und Markierung unterschiedlich. | 4 | 9 |
| [Kalender nach einer Wiederherstellung reparieren](../dev/agenda-recovery/TASK.md) | Eine ursprüngliche Startzeit kann bei der Zeitumstellung ausfallen und durch eine spätere Verschiebung doch gültig werden. Auch Termine, die vor dem Suchfenster beginnen, können dazugehören. | 4 | 9 |
| [Ein belegtes Dossier veröffentlichen](../dev/evidence-release/TASK.md) | Zwei Notizen, die nur einander zitieren, reichen als Beleg nicht aus. Ein unabhängiger Nachweis kann den Zirkel auflösen. Zurückgezogene und private Fassungen müssen draußen bleiben. | 4 | 10 |

## Was die Modelle bekommen

Jedes Projekt enthält einen kurzen englischen Auftrag, eine genaue Spezifikation, vorhandenen Python-Code und öffentliche Tests. Pro Aufgabe sind genau zwei Quelldateien zur Bearbeitung freigegeben. Die Referenzlösung und die verdeckten Tests liegen außerhalb der Arbeitskopie. Der Prüfer kontrolliert den Änderungsumfang und führt beide Testgruppen getrennt aus. Die Messung erfordert zusätzlich den regulären Abschluss des jeweiligen Harness.

- [Editorregeln](../dev/review-merge/fixture/docs/review.md) · Der Konflikt steht als Kommentar im Quellcode, damit dieser importierbar bleibt. Geprüft wird, ob beide Änderungen fachlich zusammenpassen. Das Bedienen von Git gehört nicht zu dieser Aufgabe.
- [Kalenderformat](../dev/agenda-recovery/fixture/docs/calendar.md) · Eine mitgelieferte Übergangstabelle macht das Ergebnis unabhängig von der Zeitzonendatenbank des Rechners. Ein verdeckter Test vergleicht die Umrechnung für beide Varianten doppeldeutiger Zeiten mit einer unabhängigen Suche über UTC-Minuten.
- [Publikationsregeln](../dev/evidence-release/fixture/docs/release.md) · Die Prüfung umfasst 49 kleine Belegnetze sowie Ketten von 1.500 Verweisen. Auswahl, Reihenfolge und Nummerierung der Quellen sind festgelegt.

## Wie die Tests geprüft wurden

Die drei Ausgangsstände scheitern jeweils an beiden Testgruppen. Die Referenzlösungen bestehen alle 40 Tests. Zusätzlich verändert der [Fehlertest](../../../tests/test_repository_challenges.py) jede Referenzlösung viermal einzeln. Alle zwölf absichtlich fehlerhaften Varianten bestehen die öffentlichen Tests. Jede scheitert an mindestens einem verdeckten Test.

| Aufgabe | Geprüfte Fehler in den zwölf Varianten |
|---|---|
| Editor | Zeichen statt UTF-16-Einheiten zählen, Einfügung am linken Rand einschließen, Einfügungen ignorieren, Markierungen verlieren |
| Kalender | Bei gleicher Revision den falschen Eintrag wählen, nur den Beginn prüfen, immer die erste doppelte Uhrzeit wählen, eine Serie bei einer Zeitlücke abbrechen |
| Dossier | Gleichstand bei Revisionen falsch auflösen, alphabetisch vor Belegtiefe sortieren, wiederholte Belegnummern entfernen, nur die erste Weiterleitung verfolgen |

Die Varianten wurden gezielt konstruiert. Sie belegen, dass die Tests diese Fehler finden. Sie liefern keine Schätzung für die Fehlerquote eines Modells.

### Lokal nachprüfen

```sh
python3 -B -m unittest tests.test_repository_cases tests.test_repository_challenges
```

Der zusätzliche Isolationstest auf macOS wird mit der Umgebungsvariable `CHECK_REPOSITORY_SEATBELT=1` aktiviert. Für die Abnahmetests ist kein Modell erforderlich. Das Paket ist als Entwicklungsversion gekennzeichnet. Die [Aufgaben aus v0.1](repository-cases-v0.1.md) und ihre Ergebnisse bleiben separat erhalten.
