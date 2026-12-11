# Flint 1.1: alle fünf technischen Proben bestanden

Stand: 8. Dezember 2026. **Nach dem vom Nutzer freigegebenen Speicher konnte Flint laden und alle fünf vorgesehenen technischen Proben bestehen.** Der Speicherdruck blieb durchgehend normal. Der frühere Speicherstopp bleibt unverändert dokumentiert. Ein vollständiger Leistungsvergleich wurde noch nicht gestartet.

## Einstellungen und Ergebnis

Die neue Vorbereitung `memory-freed-20261208T192142Z` verwendet dieselbe installierte Variante `flint-1.1:40b-a2b-nvfp4` mit MLX/NVFP4 und Ollama 0.40.17. Digest: `6b0c6f02bb3add72ad2a0e115330ae885cb6288971c962a184d32a8f11fb7c52`. Plan-SHA256: `20b9315b219ab7f8821670585a92d8749a11e40e59587fffcd93a4e09a2a9380`.

Unverändert gelten 131.072 Tokens Kontext je Anfrage, Temperatur 1,0, top_p 0,95 und top_k 20. Das Modell entscheidet ohne ausdrücklich gesetzten Thinking-Prefill selbst, wann es Reasoning erzeugt. Die Sampling-Werte entsprechen den [Herstellerempfehlungen](https://huggingface.co/RecursiveSI/flint-v1.1). Eine gemeinsam ausgewählte Konfiguration für einen Leistungsvergleich steht noch aus.

| Probe | Ergebnis | Modellaufrufe | Workerzeit |
|---|---|---:|---:|
| Tokenzählung und Modellaufruf abgleichen | bestanden | 1 | 6,9 s |
| Mini: Datei lesen, Prüfwert mit `finish` zurückgeben | bestanden | 2 | 7,2 s |
| Pi: Datei mit nativem Werkzeug lesen, Prüfwert zurückgeben | bestanden | 2 | 11,9 s |
| Mirror: Datei mit nativem Werkzeug lesen, Prüfwert zurückgeben | bestanden | 4 | 11,7 s |
| Vibe: Datei mit nativem Werkzeug lesen, Prüfwert zurückgeben | bestanden | 2 | 13,9 s |

Es gab **11 Generierungsanfragen bei höchstens 15 erlaubten**. Der Tokenabgleich nutzt absichtlich nur ein Ausgabetoken. Bei den vier Dateiproben wurde jeweils der echte Dateiinhalt gelesen und der frische Prüfwert korrekt zurückgegeben. Die Dateien blieben unverändert, es wurden keine Tests im Aufgaben-Workspace ausgeführt. Die CLI-Proben bestanden auch die Prüfungen ihrer Schreib- und Netzwerkbeschränkungen.

Die Zeiten enthalten das Laden des Modells und technische Einrichtung innerhalb des Workers. Vor jeder Probe lag zusätzlich die unveränderte 30-Sekunden-Vorkontrolle. Aus diesen Miniaturaufgaben lässt sich kein belastbarer Geschwindigkeitsvergleich der Harnesses ableiten.

## Speicher, Kontext und Aufräumen

Alle elf Modellaufrufe bestätigten den tatsächlich geladenen Kontext von 131.072 Tokens. Der Speicherdruck blieb in sämtlichen Monitor-Messungen auf normaler Stufe 1, die Swap-Belegung bei 11.201,12 M laut `vm.swapusage`. Vor dem vorherigen Versuch lag sie bei etwa 37.496 M. Die Swap-Werte sind globale Momentaufnahmen und keine isolierte Messung des Modellbedarfs.

Nach jeder Probe wurde das Modell entladen; alle fünf Nachkontrollen fanden eine leere Modellliste. Die abschließende Prozessprüfung bestätigte außerdem, dass kein MLX-Runner mehr lief. Kein Versuch ist noch aktiv.

Die längste Eingabe hatte 3.885 Tokens, Eingabe plus Ausgabe höchstens 4.056 Tokens. Die Prüfung bestätigt daher die Kontexteinstellung und das Verhalten bei kurzen Anfragen; sie ist kein Test eines tatsächlich gefüllten 131K-Fensters.

## Zusätzlicher Befund: Reasoning-Historie

Der Hersteller empfiehlt, zurückgegebenes `reasoning_content` in der Gesprächshistorie zu erhalten. Das wurde anhand der gespeicherten Backend-Anfragen separat geprüft:

| Ablauf | Übergänge mit Reasoning und anschließendem Aufruf | Unverändert als Reasoning-Feld weitergegeben |
|---|---:|---:|
| Mini | 1 | 0 |
| Pi | 1 | 1 |
| Mirror | 3 | 3 |
| Vibe | 1 | 1 |

Mini gab die 27 Zeichen Reasoning seiner ersten Antwort beim zweiten Aufruf nicht wieder mit. Der bestehende Mini-Ablauf speichert seine JSON-Aktion und die Werkzeugbeobachtung; das separate Thinking-Feld wird dort nicht übernommen. Die Profilanbindung erhält die tatsächlich gelieferten Felder und ergänzt fehlende Historie nicht selbst. Pi, Mirror und Vibe gaben das vorherige Reasoning bei allen fünf hier beobachteten Übergängen unverändert weiter.

Dieser zusätzliche Befund ändert die vorher festgelegten Abnahmeregeln nicht rückwirkend: Alle fünf funktionalen Proben bestanden. Vor einem Leistungsvergleich sollte die Mini-Historienregel jedoch ausdrücklich festgelegt und eine etwaige neue Bedingung separat geprüft werden. Der beobachtete Wegfall beweist weder einen Qualitätsverlust in dieser kleinen Aufgabe noch, dass Reasoning-Wiederverwendung bei allen Aufgaben gleich hilfreich ist.

## Nachvollziehbarkeit und nächster Schritt

Die neue Ausführung wurde vorab separat vorbereitet und anschließend eingefroren. 211 Ausführungsartefakte sowie 180 gebundene Quellen wurden gegen ihre Prüfsummen kontrolliert. Der vorherige Flint-Versuch, beide Ripple-Versuche und die bestehende Sechs-Modell-Auswertung bleiben unverändert. Der bereits geprüfte Quellcode wurde nicht geändert; der frühere Offline-Testlauf mit 63 bestandenen Tests und einem übersprungenen Test wurde deshalb nicht wiederholt.

Die Ergebnisse belegen die kleine technische Lese-/Antwortkette mit Mini, Pi, Mirror und Vibe. Sie bewerten weder reale Coding-, Wissens- oder Schreibaufgaben noch Flints Qualität relativ zu den bisherigen Modellen. Dafür sind zunächst die Mini-Historienregel und das Leistungsprofil gemeinsam festzulegen, danach ein gesonderter Vergleichsplan.

Die [JSON-Zusammenfassung](flint-technical-qualification-v0.1.json) enthält Prüfungen, Tokenzahlen und genaue Zeiten. Der [frühere Ressourcenbefund](flint-technical-preparation-v0.1.md) bleibt erhalten. Private Rohdaten und Prozessbelege liegen ausschließlich im lokalen Studienverzeichnis. Es wurde nichts heruntergeladen oder veröffentlicht.
