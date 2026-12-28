# OpenCode 1.19.0 im Vergleich auf drei Repository-Aufgaben

Am 26. Dezember 2026 bestand die lokale OpenCode-Integration die [Offline-Prüfung](opencode-offline-v0.1.json) und eine separate Einzelprobe. Es gilt die [tatsächlich geprüfte Konfiguration](../../integrations/opencode/README.md). Die ältere Planung für 1.18.26 bleibt als Vorgeschichte erhalten.

## Ausgeschlossene Einzelprobe

Bei der alten Pagination-Aufgabe bestand Muse Glimmer 1.5 xhigh mit Seed 42 die funktionale Abnahme. OpenCode beendete die Sitzung regulär. Alle fünf Aufrufe waren zuordenbar, alle neun Werkzeugeinsätze liefen ohne gemeldeten Fehler durch. Der überwachte Versuch dauerte 110,8 Sekunden ohne Vorprüfung und Entladen. Der lokale Ergebnisbeleg hat SHA-256 `30096a845642b6efb69edcdb0c71203f03a4fba68020f9ee2a277d77c4a949db`. Der geprüfte Commit war `89790000dc57ec1dace638a79dde695a98c1b46b`. Diese Einzelprobe belegt die Anbindung für diese Kombination. Für die anderen Modelle liegt damit noch kein Live-Nachweis unter OpenCode vor.

## Festlegung für die Messung

Jedes Modell bearbeitet die [drei neuen Aufgaben](../../tasks/coding/track-b/repository-cases-v0.1.md) mit OpenCode, Mini, Pi, Mirror und Vibe. Für jede Kombination gibt es zwei Versuche mit Seed 42 und 314159. Das ergibt 120 Positionen. In jeder der sechs Aufgaben- und Seed-Runden rotieren die Modelle und Harnesses. Die Reihenfolge ist reproduzierbar.

| Modell | Denken | Kontext je Anfrage |
|---|---|---:|
| Muse Glimmer 1.5 | xhigh | 131.072 |
| Inkling 2 Mini | max | 131.072 |
| Qwen 3.8 | xhigh | 131.072 |
| Flint 1.1 | an | 262.144 |

Die Modellpakete und Sampling-Einstellungen stammen aus den früheren Vergleichen. Alle laufen hier mit Ollama 0.40.25. Der Modellaufruf darf jeweils den freien Kontext nutzen. Für den gesamten Versuch gelten höchstens 60 Minuten einschließlich Werkzeugen und Prüfungen, ohne Gesamtlimit für Tokens. Technische Sicherungen der Harnesses bleiben aktiv. Der Controller begrenzt ausufernde Schleifen auf 10.000 Schritte. Vor jedem Versuch wird ein freies Ollama-Fenster von 30 Sekunden geprüft. Die Speicherüberwachung kann die Messung stoppen. Eine angeforderte Pause greift zwischen Versuchen.

Maßgeblich ist die erfolgreiche Abnahme der eingereichten Lösung. Zeitüberschreitungen und technisch abgebrochene Versuche bleiben im Nenner und werden getrennt ausgewiesen. Gestartete Versuche werden nicht wiederholt. Ein Stopp vor dem Start verbraucht keinen Versuch. Ein Vergleich mit direkter Antwort und Aussagen über beliebige Softwareprojekte sind mit diesem Aufbau nicht möglich.

## Reproduktion auf dem Messrechner

Der [Controller](../../local_llm_benchmark/coding_harness_study.py) läuft in einem sauberen lokalen Klon mit den installierten, geprüften CLI-Abhängigkeiten. Die [synthetischen Tests](../../tests/test_coding_harness_study.py) verwenden nur Testantworten. Die ursprünglichen Aufgabenauswahlen der vier anderen Harnesses werden ausschließlich innerhalb eines Workers durch das neue Aufgabenpaket ersetzt. Die alten Protokolle und Messergebnisse bleiben unverändert.

Der private Ordner `results/agentic-studies/opencode-comparison-v0.1` im Klon enthält den eingefrorenen Plan, die Profilbindung, den technischen Nachweis, den Fortschritt und die Einzelbelege. Der Controller unterstützt `status`, `pause` und `resume --digest <SHA256 des Plans>`. Bei einem Sicherheitsstopp vor dem Fortsetzen den protokollierten Grund prüfen.
