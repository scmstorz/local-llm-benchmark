# Ripple: erneuter Versuch mit allen fünf technischen Proben erfolgreich

Stand: 9. Dezember 2026. **Die installierte Ripple-Variante konnte diesmal laden und sämtliche fünf technischen Proben bestehen. Mini, Pi, Mirror und Vibe lasen die Datei tatsächlich und gaben den Prüfwert korrekt zurück.** Der Speicherdruck blieb in allen Monitor-Messungen normal. Der Ressourcenbedarf ist allerdings erheblich: Die von Ollama gemeldete Modellbelegung erreichte rund 44,2 GiB; die globale Swap-Belegung stieg zeitweise deutlich.

Das sind technische Funktionsprüfungen, keine Bewertung von Ripple auf den eigentlichen Coding-, Wissens- oder Schreibaufgaben. Ein Qualitätsvergleich mit Flint oder den bisherigen sechs Kandidaten wurde nicht gestartet.

## Variante und Einstellungen

Installiert ist `ripple-preview:65b` mit MLX/NVFP4, 45.759.479.234 Bytes Modelldateien, Ollama 0.40.17 und Digest `0e919750fcf07a5105d7655097b031002d6456ec2d29cebc9b54d24dd92c53f5`.

Gegenüber dem ursprünglichen technischen Profil unverändert: 131.072 Tokens Kontext je Anfrage, Temperatur 0,8, top_p 0,9, top_k 40, neutrale weitere Sampler, bis zu 60 Minuten je Probe und kein Token-Gesamtlimit. Die maximale Ausgabe nutzt den tatsächlich verbleibenden Kontext. Das sind technische Startwerte aus Ollamas Defaults, kein gemeinsam ausgewähltes endgültiges Leistungsprofil.

Ripple bietet im [Renderer dieser Ollama-Version](https://github.com/ollama/ollama/blob/v0.40.17/model/renderers/ripple.go) keinen wirksamen Schalter, mit dem sich Reasoning erzwingen oder abschalten lässt. Der Renderer ignoriert den Think-Steuerwert. In sämtlichen neun Antworten dieser kleinen Probe blieb das separate Thinking-Feld leer. Daraus folgt keine allgemeine Aussage über Ripples Reasoning bei schwierigeren Aufgaben.

## Ergebnisse

| Probe | Ergebnis | Modellaufrufe | Workerzeit |
|---|---|---:|---:|
| Tokenzählung und Modellaufruf abgleichen | bestanden | 1 | 54,0 s |
| Mini: Datei lesen und Prüfwert mit `finish` zurückgeben | bestanden | 2 | 30,5 s |
| Pi: Datei mit nativem Werkzeug lesen und Prüfwert zurückgeben | bestanden | 2 | 29,1 s |
| Mirror: Datei mit nativem Werkzeug lesen und Prüfwert zurückgeben | bestanden | 2 | 50,0 s |
| Vibe: Datei mit nativem Werkzeug lesen und Prüfwert zurückgeben | bestanden | 2 | 73,6 s |

Insgesamt wurden **neun von höchstens 15 erlaubten Generierungsanfragen** benötigt. Die Ausführung dauerte einschließlich der fünf frischen 30-Sekunden-Vorkontrollen und Bereinigung rund **6 Minuten 31 Sekunden**. Die Workerzeiten enthalten Modellladen und Einrichtung. Sie sind weder normierte Generierungsgeschwindigkeit noch eine belastbare Harness-Rangfolge.

Alle Dateiprüfwerte stammten aus tatsächlichen Leseoperationen und waren nicht vorab im Auftrag enthalten. Der Workspace blieb unverändert. Die CLI-Proben bestanden ihre Sandboxprüfungen und endeten regulär; es wurden keine Aufgaben-Tests oder Schreibaktionen ausgeführt. Vor jeder CLI-Probe wurde die gebundene installierte Harness-Identität erneut geprüft.

Mini verwendete ausdrücklich die neue Policy `mini-native-thinking-history-v0.1`. Sie erhält tatsächlich zurückgegebenes Thinking, erfindet aber kein fehlendes Feld. Da Ripple hier kein Thinking ausgab, war die Live-Prüfung einer nicht leeren Reasoning-Wiederverwendung nicht anwendbar. Die Offline-Prüfung des neuen Drivers unterscheidet vorab zwischen korrekt erhaltenem Thinking, unzulässig verlorenem Thinking und zulässiger Abwesenheit.

## Speicher, Kontext und Aufräumen

Alle neun tatsächlichen Modellaufrufe bestätigten 131.072 Tokens geladenen Kontext. Die gerenderten Prompts wurden erneut mit dem gebundenen Artefakt-Tokenizer gezählt; alle neun Tokenzahlen stimmten mit der nativen Backend-Usage überein. Die längste Eingabe hatte 4.041 Tokens, Eingabe und Ausgabe zusammen höchstens 4.056 Tokens. Ein gefülltes 131K-Fenster oder größere Kontexte wurden nicht geprüft.

Die höchste gemeldete Modellbelegung lag bei 47.461.003.472 Bytes beziehungsweise **44,2 GiB**. Die globale Swap-Belegung betrug anfangs 10.841,12 M laut `vm.swapusage` (etwa 10,6 GiB), stieg zwischenzeitlich auf 21.458,38 M (etwa 21,0 GiB) und lag am letzten Monitorpunkt bei 15.890,56 M (etwa 15,5 GiB). Die globale Zunahme am Spitzenwert war damit etwa 10,4 GiB. Diese Systemwerte isolieren den Beitrag einzelner Prozesse nicht und sind keine vollständige Messung des physischen Modellbedarfs.

Trotz dieser Swap-Aktivität blieb der gemessene macOS-Speicherdruck auf Stufe 1. Die unveränderte Schutzregel hätte bei Stufe 2 abgebrochen; sie wurde nicht gelockert. Die früheren Ladeabbrüche beweisen daher keine grundsätzliche Unverträglichkeit der Variante mit dem 64-GiB-Mac. Der neue Versuch zeigt Lauffähigkeit unter seiner beobachteten Speicherlage, keine Garantie für jede parallele Alltagslast.

Nach jeder Probe war die Modellliste leer. Die abschließende Prüfung bestätigte zusätzlich normalen Speicherdruck und keinen verbliebenen MLX-Runner. Kein Versuch läuft noch.

## Nachvollziehbarkeit und Grenzen

Die neue Vorbereitung heißt `renewed-20261209T051836Z`, Plan-SHA256 `78127d57fe80b655c37526f8082743a7375b80c2487c4ba5e18c157b5c5a745c`. 196 Ausführungsartefakte und 184 gebundene Quellen wurden kontrolliert. Der private Driver ist über seine Prüfsumme im Plan gebunden; die historischen Ripple-Kernel wurden nicht geändert. Fünf neue Offline-Driver-Prüfungen bestanden ohne Generierung. Die ursprünglichen gebundenen Ripple-Quellen blieben gegenüber dem bereits geprüften Implementierungsstand unverändert.

Die beiden früheren Ripple-Speicherstopps, die Flint-Kontextausführungen und die bisherige Sechs-Modell-Auswertung wurden anhand ihrer eingefrorenen Prüfsummen kontrolliert und bleiben erhalten. Kein früher begonnener Versuch wurde erneut ausgeführt und kein Modell neu heruntergeladen. Dies war ein vorab neu dokumentierter, ausdrücklich vom Nutzer angeforderter Versuch.

**Ripple ist damit für die kleinen technischen Aufruf-/Werkzeugketten qualifiziert.** Ob sein Qualitätsnutzen den hohen Ressourcenverbrauch rechtfertigt, bleibt offen. Vor einem vollständigen Vergleich sind das begründete Leistungsprofil, die Vergleichsbedingungen einschließlich der neuen Mini-Historie und gegebenenfalls größere Kontexte gemeinsam festzulegen. Eine alternative Quantisierung wäre ein eigenes Modellprofil.

Die [JSON-Zusammenfassung](ripple-technical-qualification-v0.1.json) enthält Prüfungen, Tokenzahlen, Speicherwerte und Prüfsummen. Der [frühere Ressourcenbefund](ripple-technical-preparation-v0.1.md) bleibt als historischer Beleg erhalten. Private Antworten, Prüfwerte und Prozessdaten bleiben lokal. Es wurde nichts veröffentlicht.
