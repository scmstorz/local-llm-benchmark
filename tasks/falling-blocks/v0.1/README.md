# Fünf Modelle bauen ein Browser-Spiel

Die [zweite Runde mit persönlichem Feedback](feedback.md) untersucht, wie die Modelle auf das erste Spielurteil reagieren.

**Frage.** Welches der fünf lokal erfolgreichen Coding-Profile liefert in höchstens einer Stunde ein Fallblock-Spiel, das ich freiwillig noch einmal spielen will? Jeder Kandidat bekommt einen eigenen leeren Ordner, dasselbe [kurze Briefing](briefing.md) und dieselben [technischen Hinweise](environment.md). Eigene Formen, Regeln und Gestaltung sind erwünscht. Originaltreue bezeichnet das vertraute Spielgefühl beim Platzieren, Drehen und Abräumen.

## Auswahl vor dem ersten Versuch

Gezählt wurden die vollständigen Abnahmen aus den drei bisherigen Coding-Aufgaben mit zwei Seeds und fünf Ausführungsweisen, einschließlich direkter Ausgabe. Die [Zehnerauswertung](../../../reports/comprehensive-comparison-with-ripple-v0.1.md) und der [Muse-Vergleich](../../../reports/muse-glimmer-1.5-vs-qwen-v0.1.md) ergeben 12 Profile. Das in beiden Berichten enthaltene Qwen 3.8 zählt einmal. Ein abgebrochener Versuch ist keine vollständige Abnahme.

| Profil | Abnahmen | Mit Vibe | Denken | Kontext pro Anfrage |
|---|---:|---:|---|---:|
| Muse Glimmer 1.5 | 30/30 | 6/6 | xhigh | 131.072 |
| Inkling 2 Mini | 29/30 | 6/6 | max | 131.072 |
| Qwen 3.8 | 27/30 | 5/6 | xhigh | 131.072 |
| Ripple Preview | 21/30 | 6/6 | modellgesteuert | 131.072 |
| Flint 1.1 | 20/30 | 6/6 | an | 262.144 |

Über alle zwölf Profile erzielte **Mistral Vibe 49/72** Abnahmen, Pi 48, Mirror 43, Mini 41 und die direkte Ausgabe 26. Bei den ausgewählten fünf lagen Vibe und Pi mit je 29/30 gleichauf. Vibe hat damit einen knappen historischen Vorsprung im Gesamtfeld. Die alten Aufgaben betrafen einen Cache, eine Paginierung und eine PHP-Migration. Sie erlauben keine Vorhersage, wer das beste Spiel baut.

## Bedingungen und Grenzen

- Mistral Vibe 2.26.1, Python-CLI mit Legacy-Harness, je eine neue Sitzung. Ollama 0.40.25. Die ursprünglichen Modellpakete, Digest-Prüfungen, Samplingparameter, Tokenizer und die gewählten Reasoning-Einstellungen werden aus den archivierten Bedingungen übernommen. Die damaligen Ollama-Versionen sind Herkunftsangaben. Die aktuelle Laufzeit und Paket-Metadaten werden separat erfasst.
- Ein Versuch pro Profil, Seed 42, höchstens 3.600 Sekunden einschließlich Laden, Tools, Denken, Schreiben und Tests. Selbst gewählter früher Abschluss ist erlaubt. Kein Token-Gesamtlimit. Die native Anfrage bekommt den nach dem Rendern verbliebenen Kontext. Der technische Schutz gegen endlose Anfragen greift bei 10.000 Aufrufen.
- Modelle laufen nacheinander. Ausführungsreihenfolge und A–E werden unabhängig ausgelost. Keine Übernahme früherer Spieldateien und keine Hilfestellung während des Versuchs. Sichtbare Fehler und unvollständige Abgaben bleiben erhalten. Bei einem Zeitlimit wird der letzte gespeicherte Stand gezeigt. Die Laufzeit und der Status erscheinen erst bei der Auflösung.
- Der lokale Rechner bleibt durch eine eigene macOS-Sandbox je Spiel geschützt. Shell, Textwerkzeuge, Python, Node und der isolierte Chromium-Testzugang sind verfügbar. Die Spiele sind statische Websites mit lokalen Assets. Die Dateiausgabe für den Browser ist auf 1.024 reguläre Dateien und 32 MiB begrenzt. Keine externen Netzaufrufe der Spiele oder der Modellwerkzeuge. Kein Zugriff auf die übrigen Abgaben oder die Bewertungsdaten.
- Das Modell darf frei entscheiden, ob es testet. `game-check` lädt jeweils eine Momentaufnahme im frischen Offline-Browser, erlaubt Tastatur, Maus und JavaScript und gibt Text, Meldungen, Maße, eine Helligkeitsvorschau sowie eine PNG-Datei zurück. Der Vibe-Modellkanal ist textbasiert. Pixelbilder werden nicht als zusätzliche Modellnachricht übermittelt.
- Die Vorprüfung testet die fünf Bindungen, die installierten Modellpakete und einen vollständigen Vibe-Werkzeugablauf mit synthetischen Nachrichten. Die Prüfseite gehört nur zur technischen Vorprüfung. Die nachgelagerte Browserprüfung und die Bewertungsseite verändern keine Abgabe.

## Unterbrechungen am 23. Dezember 2026

Der lokale Modellzugang wies einmal eine Folgeanfrage mit HTTP 409 ab, während die vorherige Antwort noch protokolliert wurde. Der erste Abschnitt wurde archiviert. Vibe hat dieselbe Sitzung mit den gespeicherten Dateien fortgesetzt. Seitdem wartet eine schnelle Folgeanfrage bis zu fünf Sekunden auf das Ende der Protokollierung. Alle Modellaufrufe laufen weiterhin einzeln und die Wartezeit zählt mit.

Nach dem ersten Speicherstopp wurde für diesen Spieltest vereinbart, einen offenen Aufruf genau einmal innerhalb des Restbudgets erneut anzufordern. Der angefangene Rechenweg einer unterbrochenen Generierung lässt sich dabei verlieren. Bisherige Dateien und abgeschlossene Arbeitsschritte bleiben erhalten. Die Fortsetzung verwendet dieselbe Vibe-Sitzung und prüft vor der Übergabe an Ollama die vollständige native Anfrage einschließlich Vorgeschichte, Werkzeugen, Sampling und Seed. Die von Vibe technisch verlangte Aufforderung zum Fortsetzen wird entfernt. Die frühere Basis-Suite zählte Speicherstopps als Ausfall.

Bei einer späteren automatischen Kontextkürzung wies die Prüfung der fortgesetzten Sitzung auch den regulären Wechsel von einer gestreamten zu einer vollständigen Antwort ab. Diese noch ungesendete Anfrage wurde nach einer technischen Korrektur im Restbudget zugestellt. Das Modell erhielt keine zusätzlichen Anweisungen zur Entwicklung.

Alle aktiven Abschnitte einschließlich erneutem Laden und bereits verbrauchter Rechenzeit zählen gegen dieselbe Stunde. Eine solche Unterbrechung kann die nutzbare Entwicklungszeit verkürzen. Die ursprünglichen Abschnitte, Stopps und Zeiten bleiben getrennt dokumentiert. Fehlt am Ende die Startdatei, zeigt die Seite das als fehlende Abgabe und lässt das persönliche Urteil frei.

## Persönlicher Test

1. Im privaten Studienordner `Spieltest.command` öffnen. Das Terminal während des Spielens geöffnet lassen. Die Startbilder zeigen den Stand kurz nach dem Laden. Jede Karte mit einer Abgabe öffnet das zugehörige Spiel in einem eigenen Tab.
2. Möglichst mit derselben Tastatur und Fenstergröße spielen. Erst das Spiel kennenlernen, dann Platzieren, Drehen, Reihen, zunehmenden Druck und – soweit vorhanden – Neustart testen. Zu einer eigenen Idee festhalten, ob sie beim Spielen wirklich hilft.
3. Pro Spiel fünf [ordinal abgestufte Kriterien](criteria.json) von 0 bis 3 vergeben. Originaltreue und gelungene Kreativität lassen sich unabhängig voneinander hoch bewerten. Dazu kommen Steuerung und Spielgefühl, Regeln und Stabilität sowie Gestaltung und Übersicht. Bei einem unspielbaren Spiel genügt die entsprechende Markierung. Ein kurzer Fehlerhinweis hilft bei der Auswertung.
4. „Noch eine Runde?“ und die persönliche Wahl getrennt von den Einzelnoten beantworten. Es gibt keine automatische Summe. Gleichstand und kein Favorit sind möglich. Auf Wunsch die Urteile vor der Auflösung als JSON sichern.
5. Die Modellzuordnung wird erst nach Bestätigung angezeigt. Der lokale Server speichert die Urteile als JSON und legt bei der Auflösung eine unveränderliche Kopie der Blindurteile an. Danach bleiben die Spiele zugänglich. Der Server endet mit Ctrl+C.

Die Bezeichnungen A–E verbergen die Modellnamen im normalen Spielablauf. Wer die privaten Laufdateien öffnet oder den Quelltext untersucht, kann die Zuordnung eventuell erkennen. Ein Spiel je Modell genügt für eine persönliche Auswahl unter diesen Abgaben. Es erlaubt keine allgemeine Rangliste für Spieleentwicklung.

## Technische Bedienung

Die Ausführung erfordert die registrierten lokalen Modelle, die archivierten Pläne und Tokenizer, das gepinnte Vibe, Playwright samt Chromium und macOS auf Apple Silicon. Die Messdaten einschließlich Modellzuordnung und Spielständen liegen privat unter `results/agentic-studies/falling-blocks-v0.1/<Studienname>`. Ein bestehender Versuch wird nicht überschrieben. Das folgende Beispiel nutzt einen neuen Studiennamen.

```sh
study=spieltest-neu
python3 -B -m local_llm_benchmark.falling_blocks prepare "$study"
python3 -B -m local_llm_benchmark.falling_blocks start "$study"
python3 -B -m local_llm_benchmark.falling_blocks status "$study"
python3 -B -m local_llm_benchmark.game_review publish "$study"
python3 -B -m local_llm_benchmark.game_review open "$study"
```

`publish` erstellt ausschließlich lokale Vorschauen und den Starter. Eine Datei `PAUSE` im Studienordner hält den nächsten Versuch zurück. Nach dem Entfernen der Markierung setzt `start` an der nächsten offenen Position fort. Die Überwachung protokolliert Stopps und technische Ursachen unter `events.jsonl`, `state.json` und je Versuch unter `watchdog/`. Die Speicherüberwachung und der Zeitwächter bleiben während der Modellläufe aktiv.
