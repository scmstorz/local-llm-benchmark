# Gemeinsames Vergleichsprogramm v0.1

Stand: 30. November 2026. **Vorbereitung, noch kein ausführbarer Laufplan.**
Der Eigentümer hat alle sechs bisherigen Kandidaten, die gemeinsame Aufgaben-
und Harness-Abdeckung, zwei Wiederholungen und die Prüfung alter Rohdaten
ausgewählt. Profile werden wie zuvor gemeinsam festgelegt. Dieser Stand
autorisiert keinen großen Modelllauf.

## Fragestellung und Umfang

Welche Modell-/Ablauf-Kombination hilft bei den vorhandenen Aufgaben am besten?
Jedes Modell erhält dieselben 25 Aufgaben und dieselben jeweils passenden
Abläufe. Die 23 Fälle der unveränderten `tasks/core-suite-v0.1.json` werden um
die beiden vorhandenen praktischen Dokument-/Textfälle ergänzt. Sie bleiben
ausdrücklich bekanntes Kalibrierungs- und Entwicklungsmaterial; die alten
Fallbeschreibungen mit `scored_benchmark_case: false` werden nicht umgeschrieben.
Das Programm ist kein neuer unabhängiger Holdout.

| Aufgabenfamilie | Verschiedene Aufgaben | Kombinationen je Modell/Wiederholung | Abläufe |
|---|---:|---:|---|
| Zusammenfassungen | 3 | 3 | direkte Antwort |
| Wissensfragen | 10 | 10 | direkte Antwort |
| Quellengebundene kurze Texte | 2 | 2 | direkte Antwort |
| Coding | 3 | 15 | direkt, Mini, Pi, Mirror, Vibe |
| Log-Untersuchungen | 3 | 6 | Mini, Pi |
| Dokumentauswertung verschiedener Formate | 2 | 5 | Rollout: kanonisch/Mini/Pi; Lieferant: Mini/Pi |
| Praktische Dokument-/Textfälle | 2 | 2 | direkte Antwort aus dem vollständigen Quellenpaket |
| **Gesamt** | **25** | **43** | |

Sechs Modelle × 43 Kombinationen × zwei Wiederholungen = **516 Plätze**.
Zunächst werden fehlende Plätze mit Seed 42 ergänzt, danach folgt Seed 314159.
Die Seeds kennzeichnen die Wiederholungen; sie garantieren weder identische
Zufallsfolgen zwischen Modellen noch reproduzierbare autonome Werkzeugabläufe.
Die Reihenfolge neuer Versuche rotiert über Modelle. Historische Reihenfolgen
bleiben dokumentiert und werden nicht nachträglich als solche Rotation ausgegeben.

## Profile und gemeinsame Grenzen

| Modell | Thinking | Temperatur | top_p | top_k | Ausgangspunkt |
|---|---|---:|---:|---:|---|
| Qwen 3.8 27B | xhigh | 1,0 | 0,95 | 20 | unverändert aus dem aktuellen Basislauf |
| Gemma 4 31B | an | 1,0 | 0,95 | 64 | bisheriges Workflow-Profil |
| Inkling 2 Mini | max | 1,0 | 1,0 | 0 | unverändert aus dem aktuellen Basislauf |
| Nemotron Bolt | an | 1,0 | 0,95 | Modellvorgabe | unverändert aus dem aktuellen Basislauf |
| Nemotron Lightning | an | 1,0 | 0,95 | Modellvorgabe | bisheriges Profil, neu an Ollama 0.40.17 gebunden |
| Ornith 1.5 | an | 0,6 | 0,95 | 20 | bisheriges Profil, neu an Ollama 0.40.17 gebunden |

Die vollständigen Sampling- und History-Einstellungen stehen im generierten
`profiles.json`; Qwen/Inkling behalten auch die expliziten min_p- und
Penalty-Werte. Keine Behauptung, dass dies universell optimale Profile seien.
Bei Gemma bleibt die bisherige History-Regel `current_turn_tool_calls_only`,
bei Ornith die bisherige Reasoning-Wiedergabe über `content_think_tags`.
Diese Regeln benötigen eine Prüfung im tatsächlich vorgesehenen Adapter.

Gemeinsam gelten 131.072 Tokens Kontext **pro Anfrage**, tatsächlich noch freier
Kontext für Denken und Antwort, kein aggregiertes Tokenlimit und 3.600 Sekunden
Sicherheitszeit je vollständigem Versuch. Der initiale technische
`num_predict`-Wert 131.071 ist kein pauschales Ausgabeversprechen: der Gateway
muss nach dem Rendern Prompt, Werkzeugdefinitionen und Reserve abziehen.
Mirror behält seine eigene 600-Sekunden-Grenze je nativer Anfrage. Diese
Einschränkung wird ausgewiesen, nicht stillschweigend entfernt. Die bisherigen
Notgrenzen von 10.000 Modellanfragen und 20.000 Controller-Schritten gelten
weiter. Keine automatischen Wiederholungen eines begonnenen Versuchs.

Die erfassten Metadaten zeigen unveränderte Modell-Digests, Ollama 0.40.17 und
identische installierte Pi-/Mirror-/Vibe-Versionen. Bei Ornith fehlen explizite
Thinking-, Renderer- und Parser-Metadaten. Ein positiver technischer Nachweis
ist erforderlich; eine erfolgreiche Metadatenprüfung genügt dafür nicht.
Ebenso belegt die architektonische Kontextkapazität keine Speicherstabilität
bei diesem tatsächlichen Kontext auf dem vorhandenen Rechner.

## Anrechnung alter Versuche

Auswahlregel vor neuen Generierungen: bevorzugte Quelle ist der abgeschlossene
123-Plätze-Basislauf. Ein vorhandener Rohversuch wird nur bei gleichem Modell-
Artefakt, Runtime, vollständigem Profil, Seed, Fall/Quellen, Ablaufkern,
Werkzeugen, Anfragegrenzen und Zeitbudget übernommen. Die aktuell gebundenen
Quellen und installierten Harness-Identitäten müssen weiterhin übereinstimmen.
Ein besserer alter Score ist kein Auswahlgrund.

* **Erfolgreiche und echte fehlgeschlagene Versuche gleich behandeln.** Die
  Wiederverwendung umfasst auch Timeouts, native Limits und Parser-/Transport-
  Fehler. Sie erzeugt keinen ausschließlich aus Erfolgen bestehenden Datensatz.
* **Äußere Unterbrechungen separat behandeln.** Die fünf Eigentümerpausen und
  die Ressourcenunterbrechung bleiben sichtbar, ohne Modellscore null.
  Vorgeschlagene neue Versuche für diese sechs Plätze erhalten neue Identitäten
  und müssen im späteren gemeinsamen Laufplan ausdrücklich enthalten sein.
  Die alten Zellen werden weder wiederaufgenommen noch überschrieben.
* **Kein zusätzlicher Repeat durch doppelte Quellen.** Die frühere Qwen-
  Kalibrierung ist Profilauswahl beziehungsweise nochmals Seed 42, kein zweiter
  Versuch mit Seed 314159. Ihr Werkzeugblock hatte zusätzlich ein anderes Limit.
* **Abweichende Bedingungen nicht vermischen.** Die früheren praktischen Piloten
  hatten 65.536 Kontext, 32.768 Ausgabe und 1.800 Sekunden; der erste zusätzlich
  Ollama 0.40.5. Die alten Basis- und Bestätigungsläufe verwendeten ebenfalls
  andere Runtime/Profile. Sie bleiben Kontextbelege, keine neuen Kohortenzellen.

Die Mirror-Amendierung änderte den Umgang mit einem bereits vorhandenen
600-Sekunden-Limit beim Fortsetzen der Studie. Native Anfragen, Werkzeuge und
Zeitbudgets wurden nicht verändert. Daher bleiben die Rohversuche verwendbar,
aber die ursprünglichen Statuswerte erhalten: Zelle 055 bleibt Infrastruktur-
fehler, Zelle 071 Aufgabenlimit. Keine rückwirkende Umwertung.

Historische versus neue Epochen unterscheiden sich in Datum, Reihenfolge und
möglicher thermischer Ausgangslage. Laufzeiten werden entsprechend getrennt
ausgewiesen. Die Anrechnung ist keine Behauptung eines vollständig frisch
randomisierten Sechs-Modell-Experiments.

## Bewertung und nächste Freigabeschritte

Die bestehenden aufgabenspezifischen Rubriken bleiben Grundlage. Vor weiteren
Generierungen wird ein einheitliches Bewertungsprotokoll festgehalten. Die
anrechenbaren Rohantworten kommen mit den neuen Antworten in eine neue
maskierte Bewertung; vorhandene Urteile bleiben unverändert und werden nicht
als Punkte in die neue Kohorte importiert. Quellen-/Schlussfolgerungsprüfung,
Lesbarkeit, formale Anforderungen, Transport, Zuverlässigkeit und Laufzeit
bleiben getrennt sichtbar. Ergebnisse werden je Aufgabenfamilie und Ablauf
berichtet. Es gibt keinen universellen Summenscore über ungleiche Rubriken.
Bekannte Aufgaben und bereits sichtbare frühere Modellantworten begrenzen die
Unabhängigkeit späterer Urteile; keine Behauptung vollständiger Verblindung.

Nächste Schritte, einzeln mit Rückmeldung:

1. Profilvorschlag und sechs ausdrücklich neue Versuche nach äußeren
   Unterbrechungen gemeinsam bestätigen.
2. Sechs-Profile-Controller und direkten Adapter für die beiden praktischen
   Fälle additiv anbinden, offline prüfen. Alte eingefrorene Laufkerne bleiben
   unverändert. Der vorhandene Controller ist auf 123 Plätze festgelegt und
   darf für das neue Programm nicht einfach umgeschrieben werden.
3. Gemma, Lightning und Ornith mit begrenzten aktuellen Werkzeug-/History-/
   Kontextproben prüfen, einschließlich der tatsächlich verwendeten Harnesses.
   Ausfälle sichtbar dokumentieren, keine stillen Profiländerungen.
4. Danach ausführbaren Plan, verbleibende Anfragen-/Versuchszahl, Bewertungs-
   verfahren und Ressourcenfenster vorlegen; erst dann den großen Lauf starten.

`python3 -m local_llm_benchmark.comprehensive_comparison --help` beschreibt die
rein lokale Vorbereitung aus bereits gespeicherten Metadaten. Das Modul kann
keine Modelle aufrufen, laden, entladen oder die Benchmark ausführen. Matrix,
Profile, Quellenprüfung und Freeze liegen im privaten Ergebnisverzeichnis.
