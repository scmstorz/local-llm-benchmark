# Zweite Runde mit persönlichem Feedback

Kann dasselbe lokale Modell eine eigene Abgabe anhand eines knappen Spielurteils verbessern? Im Mittelpunkt steht, ob ein unspielbares Spiel anschließend funktioniert und ob Änderungen an einem funktionierenden Spiel dem Spieler helfen.

## Versuchsaufbau

Vier Modelle erhalten jeweils eine eigene unveränderte Kopie ihres ersten Spiels, das ursprüngliche [Briefing](briefing.md), die persönliche Anmerkung im Wortlaut und alle vom Spieler vergebenen Einzelnoten. Soweit vorhanden sehen sie auch die Antwort auf „Noch eine Runde?“ und die Kennzeichnung „nicht spielbar“. Der Gesamtsieger, fremde Urteile und technische Diagnosen anderer Prüfer bleiben außen vor. Die neue Vibe-Sitzung enthält keinen früheren Gesprächsverlauf. Die Werkzeuge, Modellprofile, Kontextgrößen und der Seed 42 bleiben gleich. Vibe darf selbst entscheiden, wie es entwickelt und testet.

- Die vier Überarbeitungen laufen nacheinander in zufälliger Reihenfolge. Die Spielbuchstaben bleiben für den Vergleich erhalten. Die erste Runde ist bereits aufgelöst. Die zweite Runde ist daher kein unabhängiger Blindtest.
- Für Ripple lag keine Datei vor. Nach den vier Überarbeitungen erhält es eine eigene Gelegenheit zur Erstabgabe im leeren Arbeitsordner. Es gibt keine erfundene Rückmeldung und keine Aussage über eine Verbesserung.
- Jedes Modell hat höchstens 30 aktive Minuten einschließlich Laden und Testen. Bei Speicherdruck werden Modell und Werkzeuge gestoppt. Vor dem nächsten Start müssen drei Minuten mit normalen Werten vorliegen. Ein unterbrochener, noch offener Modellaufruf darf einmal innerhalb der Restzeit mit identischen Eingabedaten erneut angefordert werden. Beide Abschnitte zählen gegen dasselbe Budget.
- SHA-256-Prüfsummen sichern den Bezug zu den ersten Dateien und Urteilen. Eingaben, Zwischenstände, technische Stopps, Laufzeit und Browserprüfungen liegen im neuen Studienordner. Ein unveränderter Dateistand wird als solcher dokumentiert. Die Urteile der ersten Runde bleiben erhalten.

## Spielen und beurteilen

Über `Spieltest.command` im neuen Studienordner zuerst die aktuelle Fassung öffnen. Zum Vergleich kann der Spieler die Erstfassung in einem zweiten Tab starten. Möglichst dieselbe Fenstergröße und dieselben Eingaben verwenden. Nur die aktuelle Fassung anhand der [fünf bisherigen Kriterien](criteria.json) beurteilen. Bei einem Ausfall genügt „Nicht spielbar“. Eine fehlende Startdatei wird ohne Note ausgewiesen. Im Bewertungsfenster steht zusätzlich der Kommentar aus der ersten Runde. Die freiwillige Frage zur Umsetzung des Feedbacks hat vier Antworten (ja, teilweise, nein, unklar). Sie zählt getrennt von den Einzelnoten, der Lust auf eine weitere Runde und der Wahl des Favoriten.

Eine in der Erstfassung fehlende Einzelbewertung wird nicht als null angesetzt. Ob ein früheres Problem behoben ist, ob ein neues Problem auftritt und welche Fassung der Nutzer tatsächlich spielen würde, sind getrennte Fragen. Im ersten Durchgang wurde eine Abgabe im Freitext als unspielbar bezeichnet, obwohl dazu Einzelnoten vorliegen. Beide Angaben bleiben erhalten. Die vier Überarbeitungen erlauben keine allgemeine Rangliste. Für eine kausale Aussage über den Nutzen von Feedback fehlt ein Vergleich mit derselben zusätzlichen Entwicklungszeit ohne Feedback.

## Technische Bedienung

Der Ausgangsordner muss bereits eine bestätigte persönliche Auflösung enthalten. Ein neuer Studienname ist erforderlich. Das Beispiel zeigt die getrennten Schritte auf dem lokalen Testgerät.

```sh
study=feedback-neu
source_study=spieltest-20261223
python3 -B -m local_llm_benchmark.game_feedback prepare "$study" "$source_study"
python3 -B -m local_llm_benchmark.game_feedback start "$study"
python3 -B -m local_llm_benchmark.game_feedback status "$study"
python3 -B -m local_llm_benchmark.game_review publish "$study"
python3 -B -m local_llm_benchmark.game_review open "$study"
```

Der Befehl `publish` erzeugt lokale Vorschaubilder und den Starter. Eine Datei `PAUSE` im Studienordner verhindert den Start der nächsten Position. Nach einem technischen Stopp zuerst die Ursache in `state.json`, `events.jsonl` und dem betroffenen Versuchsordner prüfen. Ein erneuter Start überspringt gespeicherte Ergebnisse. Nur qualifizierte offene Anfragen nach Speicherdruck können im Restbudget weiterlaufen.
