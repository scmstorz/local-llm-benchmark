# Coding-Vergleich mit erweiterten Werkzeugen

Am 26. Dezember 2026 wurde die Werkzeugauswahl für [drei Repository-Aufgaben](../../tasks/coding/track-b/repository-cases-v0.1.md) erweitert. Ein Modell soll die Struktur einer fremden Arbeitskopie untersuchen, gezielt nach Code suchen und vor der Abgabe seine Änderungen kontrollieren können.

## Was ändert sich?

| Harness | Zugang und zusätzliche Möglichkeiten |
|---|---|
| Mini | Die neue JSON-Aktion `inspect` ergänzt Lesen, Schreiben, Ersetzen und öffentliche Tests. |
| Pi | `bash` kann die Dateiansicht aufrufen. Der öffentliche Testbefehl verwendet denselben Python-Prozess wie die macOS-Freigabe. Die Statistik trennt Abfragen und Testläufe. |
| OpenCode | `bash` unterstützt die Dateiansicht zusätzlich zum öffentlichen Testbefehl. Die Fehlerbehandlung und die Erkennung wiederholter Werkzeugaufrufe bleiben aktiv. |
| Mirror und Vibe | Die neuen Git-Abfragen, `tree`, `nl`, `sort` und `uniq` ergänzen ihre nativen Werkzeuge. Vorhandene Shell-Funktionen und der temporäre Platz für eigene Tests bleiben erhalten. |

Der [Reader](../../local_llm_benchmark/repository_inspect.py) bietet einen begrenzten Satz vertrauter Befehle. Er kennt ausschließlich die freigegebenen Dateien der jeweiligen Aufgabe. Die [Anbindung](../../local_llm_benchmark/repository_tools.py) übergibt den Auftrag an einen isolierten Python-Prozess. Der Reader verarbeitet die Argumente als Daten. Die Modellhistorie enthält den angeforderten Befehl und sein Ergebnis.

| Ziel | Möglicher Aufruf |
|---|---|
| Arbeitskopie ansehen | `ls -la && cat docs/delivery.md` |
| Dateien finden | `find src -type f -name '*.py'` |
| Implementierung suchen | `rg -n 'dispatch' src` |
| Zeilen ansehen | `sed -n '10,30p' src/bulletin/dispatch.py` |
| Änderungen prüfen | `git status --short && git diff -- src` |
| Anfangsfassung anzeigen | `git show HEAD:src/bulletin/dispatch.py` |

Die Git-Ansicht vergleicht den aktuellen Dateiinhalt mit einer Kopie der anfänglichen Aufgabendateien. Sie braucht dazu keinen Zugriff auf das Git-Verzeichnis. Historie, Index und echte Branches sind damit nicht verfügbar. Ausgabeformate und unterstützte Optionen können von den Unix-Originalen abweichen. Die gemeinsame Abfragesprache kennt einfache Pipes und Befehlsfolgen. Für eine Abfrage gelten maximal 4.096 Zeichen, zwölf Teilbefehle, fünf Sekunden und 32.000 Ausgabezeichen plus Kürzungshinweis. Für das Schreiben gelten die bisherigen Zielpfade.

## Abgrenzung und Vergleichbarkeit

Der erste Lauf wurde bei Position 10 angehalten. Er bleibt separat archiviert. Eine Übernahme seiner Ergebnisse würde unterschiedliche Werkzeugrechte innerhalb desselben Vergleichs vermischen. Der neue Plan sieht alle 120 Positionen neu vor. Vier Modelle bearbeiten je drei Aufgaben mit fünf Harnesses und zwei Seeds. Die Einzelprobe auf der alten Pagination-Aufgabe zählt nicht dazu. Die ursprünglichen Modellprofile, Kontextgrößen und 60 Minuten pro Versuch bleiben erhalten.

Die [Prüfung der vier bestehenden Harnesses](../../tests/test_coding_harness_study.py) verwendet simulierte Modellantworten und echte Werkzeugaufrufe. Die Prüfung erwartet bei der unbearbeiteten Aufgabenversion fehlschlagende öffentliche Tests. Sie kontrolliert, ob das Modell das tatsächliche Ergebnis erhält. Die [OpenCode-Prüfung](opencode-offline-v0.3.json) kontrolliert zusätzlich einen Diff nach einer Änderung und den Schleifenstopp bei wiederholtem `ls`. Die [Tests der Dateiansicht](../../tests/test_repository_tools.py) prüfen unter anderem ungültige Pfade, nicht gelistete Dateien, symbolische Links, Schreibversuche und verkettete Abfragen.

Der Vergleich misst vollständige Kombinationen aus Modell, Harness und erlaubten Werkzeugen. Die Native-Werkzeuge der Harnesses unterscheiden sich weiterhin. Aus drei Aufgaben lassen sich keine belastbaren Aussagen über alle Softwareprojekte ableiten.
