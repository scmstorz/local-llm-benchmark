# Schach · Partietraining

[Bericht zu Schritt 4](../../../reports/chess-transfer-pilot-v0.1.md) · [Vorherige sechs Entwicklungsfälle](../v0.1/README.md)

Der Schüler wählt einen von zwei Kandidaten und probiert eine konkrete Fortsetzung. Danach folgt der Vergleich mit dem anderen Zug. Die Orientierung bleibt konstant. Der Hinweis nennt eine Idee, ein weiterer Klick markiert die Figur. Die Auflösung ist jederzeit während der Suche nach dem Übungszug erreichbar. Bei einer anderen legalen Idee gibt es einen Kommentar, wenn dafür einer vorliegt. Die Seite kann neue Züge nicht selbst bewerten.

Beim Weiterspielen bewegt sich die Figur sichtbar vom Start zum Ziel. Ein automatisch vorgespielter Gegenzug folgt nach einer kurzen Pause. Unter dem Brett stehen Figur und Felder. „Wiederholen“ spielt die Bewegung erneut ab, „Beide Züge“ zeigt auch die automatische Antwort. Die Übung und ein bereits aufgedeckter Hinweis bleiben dabei erhalten. Beim Vergleich beginnt die andere Variante wieder in der Ausgangsstellung. Bei aktivierter Systemeinstellung „Bewegung reduzieren“ startet die Bewegung nur über „Abspielen“.

## Aus einem vorhandenen Lauf erzeugen

Vom Projektstamm mit Python ab 3.11 und der optionalen Abhängigkeit `chess==1.11.2`.

```sh
python3 -m local_llm_benchmark.chess_transfer PFAD_ZUR_STUDIE
python3 -m unittest discover -s tests -p 'test_chess*.py'
```

Der [Generator](../../../local_llm_benchmark/chess_transfer.py) liest die lokalen Eingaben, überprüft die Varianten und erstellt `Partietraining.html` sowie `metrics.json` im Studienordner. Die HTML-Datei nutzt ausschließlich eingebettete Daten. Als Sprungziel funktioniert die Fallnummer, etwa `Partietraining.html#04`. Das Brett unterstützt Antippen, Ziehen und Pfeiltasten mit Eingabe. Züge erscheinen in deutscher Notation. Die Seite speichert keine Antworten und nimmt keine Verbindung zu einer Engine auf.

Die vollständigen Studiendaten enthalten persönliche Trainingsstellungen und sind im Repository nicht enthalten. Die [Tests](../../../tests/test_chess_transfer.py) verwenden nur öffentliche Schachregeln und kleine künstliche Beispiele. Die geführte Lektion benötigt vom Autor geschriebene Fragen und Erklärungen.

## Format einer Studie

- `cases.json` enthält eine geordnete Liste wie im ursprünglichen Harness mit numerischer Zeichenkette als ID, Phase, Zugvorgeschichte oder FEN, Bezugszug und Alternative. Züge im Eingabeformat sind englische SAN.
- `baseline/00.json` und fortlaufend die [Ausgabe des ursprünglichen Harness](../../../local_llm_benchmark/chess_harness.py). Die Reihenfolge muss mit der Fallliste übereinstimmen.
- `control/ID.json` enthält vier Suchen im Format von [Evidence.analyse](../../../local_llm_benchmark/chess_evidence.py). Erst Alternative und Bezugszug mit je 2,7 Millionen Knoten, dann je 900.000 ab den Folgebrettern in ursprünglicher Reihenfolge.
- `extra/ID_*.json` enthält je eine weitere Suche. Ein vorgegebener Zug kann geprüft werden, indem man ab dem entstehenden Brett weitersucht. Die Auswertung weist gesondert aus, ob der Zug tatsächlich Teil einer Hauptvariante war.
- `coaching.json` enthält je Fall `id`, `title`, `intro`, `takeaway`, `signal` und `branches`. Das erwartete Signal muss dem Ergebnis beider Suchen entsprechen. Mögliche Werte sind `first`, `second`, `near`, `uncertain` und `mate`. Für zwei Abstände unter 75 Centipawns gilt `near`, ohne dass damit die Züge als gleichwertig bewiesen sind.
- Optional enthält `coaching-display.json` redaktionell überarbeitete Lektionen, jeweils unter ihrer ID im selben Format wie ein Eintrag in `coaching.json`. So bleiben die ursprünglichen Formulierungen erhalten. Die Züge, ihre Reihenfolge und der Übungszeitpunkt müssen identisch bleiben. Die Prüfungen für Deckungspfeile und Signal gelten auch für die Überarbeitung.

Jeder der beiden Zweige enthält den Kandidaten in `move`, die Aufgabe in `ask`, einen ersten `hint` und eine Liste `line` aus Einträgen wie `["Nf3", "Der Springer greift e5 an.", "f3e5"]`. Die Pfeile sind optional und müssen auf reale Angriffs- oder Deckungsfelder der Figur zeigen. Der optionale Wert `after` gibt die Zahl bereits vorgespielter Halbzüge nach dem Kandidaten an. Der nächste Eintrag ist der gesuchte Übungszug. `notes` ordnet anderen legalen SAN-Zügen gezielte Rückmeldungen zu. Je nach Aufgabe kann der Übungszug auch ein ausdrücklich zu untersuchender Fehler sein.

Die Prüfung kontrolliert die Stellung, den Zug, den gezeigten Verlauf und die Pfeile. Was ein Spieler beabsichtigte und ob der Text erklärt, warum eine Idee funktioniert, bleibt eine inhaltliche Frage.
