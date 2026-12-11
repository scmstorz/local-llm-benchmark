# Flint: 262.144 Kontext mit langen Eingaben geprüft

Stand: 8. Dezember 2026. **Flint konnte auf dem Mac mit 262.144 Tokens Kontext arbeiten und drei Prüfwerte über Eingaben mit bis zu 229.331 Tokens korrekt wiederfinden.** Die korrigierte Mini-Lese-/Finish-Kette bestand ebenfalls bei dieser Kontexteinstellung. Der Speicherdruck blieb in sämtlichen Messungen normal; die Swap-Belegung stieg während der Proben nicht. Unter diesen Speicherbedingungen ist 262.144 ein begründetes Ziel für Flints künftiges Leistungsprofil.

Es handelt sich um technische Kapazitäts- und einfache Wiederfindeproben. Ein vollständiger Leistungsvergleich oder ein allgemeiner Test langen Dokumentenverständnisses wurde nicht durchgeführt.

## Beobachtete Ergebnisse

| Eingabetokens | Prüfwerte korrekt | Workerzeit | Eingabeverarbeitung | Reasoning und Antwort | Höchste von Ollama gemeldete Modellbelegung |
|---:|---:|---:|---:|---:|---:|
| 32.737 | 3/3 | 32,1 s | 22,7 s | 3,2 s | 23,0 GiB |
| 131.055 | 3/3 | 4 min 32,5 s | 3 min 58,1 s | 27,8 s | 30,9 GiB |
| 229.331 | 3/3 | 12 min 55,9 s | 12 min 44,1 s | 5,9 s | 35,4 GiB |

Die Eingaben bestanden aus unterschiedlichen fiktiven deutschen Notizen. Genau drei ausdrücklich markierte Prüfeinträge lagen nahe 5 %, 50 % und 95 % der tokenisierten Eingabe. Frische Zufallswerte standen in den Quellnotizen; das Ausgabe-JSON-Schema enthielt keine richtigen Werte oder entsprechenden Enums. Alle neun Werte wurden korrekt zurückgegeben. Das ist eine einzelne Beobachtung je Eingabegröße und keine geschätzte Erfolgswahrscheinlichkeit.

Die Workerzeiten enthalten Einrichtung und Modellladen. Vor jedem Worker lag zusätzlich eine frische 30-Sekunden-Vorkontrolle; danach erfolgte die Entladung. Die Eingabe-/Ausgabezeiten stammen aus den nativen Ollama-Messwerten. Die deutlich längere Verarbeitung gehört zur tatsächlich langen Eingabe, nicht allein zur größeren Kontexteinstellung. Es wurden unterschiedliche Eingaben und Ausgaben geprüft; daraus folgt keine allgemeine Laufzeitformel.

Zusätzlich bestanden der kurze Tokenabgleich mit einem absichtlich auf ein Ausgabetoken begrenzten Aufruf sowie die korrigierte Mini-Lese-/Finish-Probe mit zwei Aufrufen. Mini übernahm 27 Zeichen Thinking aus der ersten Antwort exakt in die zweite Anfrage; dies wurde im Client-Request, im nativen Backend-Request und im gerenderten Prompt bestätigt. Die Datei blieb unverändert und der Prüfwert wurde korrekt zurückgegeben. Der Mini-Worker dauerte 9,8 Sekunden.

Insgesamt gab es **sechs Generierungsanfragen**: einen Tokenabgleich, drei lange Eingaben und zwei Mini-Aufrufe. Es wurde keine Suite-Aufgabe gestartet und keine bereits begonnene Probe wiederholt.

## Kontext, Speicher und verbleibender Ausgabeplatz

Alle sechs Anfragen bestätigten tatsächlich geladenen Kontext von 262.144 Tokens. Die Tokenzahlen sämtlicher tatsächlich gerenderter Prompts wurden erneut mit dem gebundenen Artefakt-Tokenizer gezählt und stimmten mit der nativen Backend-Usage überein. Quellen wurden weder abgeschnitten noch durch Kontextverschiebung entfernt.

Bei der größten Eingabe blieben **32.813 Tokens für neues Reasoning und Antwort**. Diese Reserve war eine Untergrenze für die vorbereitete Eingabe, keine pauschale Ausgabeobergrenze. Der tatsächliche Aufruf erzeugte 153 Tokens. Getestet wurden somit höchstens 229.484 Tokens für Eingabe und Ausgabe zusammen; ein vollständig gefülltes 262K-Fenster und eine anschließend ausgeschöpfte 32K-Ausgabe wurden nicht geprüft.

Die Speicherüberwachung erfasste ungefähr alle fünf Sekunden macOS-Speicherdruck, globale Swap-Belegung, freie Seiten und Kompressor sowie Ollamas Angaben zum geladenen Modell. Stufe 1 blieb in allen Messungen bestehen, der Swap-Wert bei 11.057,12 M laut `vm.swapusage`. Die in der Tabelle genannte Modellbelegung ist die höchste beobachtete Ollama-Angabe einschließlich verfügbarer Nachkontrolle, keine isolierte Messung sämtlichen physischen Prozess-/GPU-Speichers. Runner-RSS konnte der Prozessfilter nicht gesondert erfassen; dieser Wert wird deshalb nicht als null ausgegeben.

Nach jeder Probe war die Modellliste leer. Die abschließende Prozessprüfung bestätigte außerdem normalen Speicherdruck und keinen verbliebenen MLX-Runner. Es läuft kein Versuch mehr.

## Kalibrierungsstopp und Korrektur der Thinking-Beschreibung

Der erste Plan hielt nach der 32K-Probe an: Die Offline-Vorberechnung hatte 32.736 Tokens erwartet, der tatsächliche Prompt enthielt 32.737. Die Antwort war korrekt, die native Tokenzählung des Gateways stimmte bereits mit dem Backend überein und es gab keine Speicherwarnung. Der Fehler lag in meiner zusätzlichen Offline-Nachbildung des Prompts: Sie hatte den abschließenden Startmarker `<think>` nicht berücksichtigt.

Die Ursache wurde am gespeicherten Prompt und im gepinnten [Ollama-Servercode 0.40.17](https://github.com/ollama/ollama/blob/v0.40.17/server/routes.go) geprüft. Bei diesem Modell setzt Ollama einen fehlenden `think`-Parameter intern auf `true`. Der [Flint-Renderer](https://github.com/ollama/ollama/blob/v0.40.17/model/renderers/flint.go) ergänzt daraufhin den Thinking-Startmarker.

**Die frühere Beschreibung „das Modell entscheidet selbst“ beziehungsweise „kein Thinking-Prefill“ war für den effektiven Backend-Pfad falsch.** Richtig ist: Unser Client ließ `think` weg; Ollama aktivierte Thinking standardmäßig. Das gilt auch für die früheren Flint-Proben mit demselben Backend. Die API-Einstellung und das Modellverhalten wurden für die Fortsetzung nicht geändert. Historische Registry-Labels wie `model_default_no_prefill` bleiben im Originalbeleg erhalten und dürfen nicht als Nachweis eines fehlenden tatsächlichen Prefills gelesen werden. Im künftigen Leistungsprofil sollte Thinking ausdrücklich als aktiviert festgehalten werden.

Der erste Versuch bleibt mit seinem ursprünglichen Status `technical_failure` erhalten. Seine zwei begonnenen Proben wurden nicht wiederholt. Nach Korrektur und Offline-Tests wurde ein neuer Plan ausschließlich für die drei zuvor ungestarteten Proben erstellt. Die langen Eingaben, ihre richtigen Werte, der Mini-Prüfwert, Sampler und Schutzregeln blieben gleich. Nur erwarteter Prompt-Hash und Eingabetokenzahl wurden um den beobachteten Marker korrigiert. Diese drei Folgeproben bestanden alle vorgesehenen Prüfungen. Die korrekte 32K-Antwort wird berichtet, ohne den ursprünglichen formalen Fehlerstatus nachträglich umzuschreiben.

## Provenienz und Empfehlung

Installiert: `flint-1.1:40b-a2b-nvfp4`, MLX/NVFP4, Ollama 0.40.17, Digest `6b0c6f02bb3add72ad2a0e115330ae885cb6288971c962a184d32a8f11fb7c52`. Unverändert: Temperatur 1,0, top_p 0,95, top_k 20, bis zu 60 Minuten je Probe, kein Token-Gesamtlimit, tatsächlich verbleibender Kontext als Ausgabeobergrenze und normaler Speicherdruck als Voraussetzung. Die Herstellerwerte und das dokumentierte Kontextmaximum stehen in der [Flint-Modellkarte](https://huggingface.co/RecursiveSI/flint-v1.1).

| Ausführung | Plan-SHA256 | Zustand |
|---|---|---|
| `preparation-20261208T203754Z` | `87afc16e2f28b402c8fc88f1f161aef5fdb6f578a12730a36d77a21fbafe6881` | bei eigener Offline-Kalibrierung gestoppt, Belege erhalten |
| `calibrated-unstarted-20261208T204439Z` | `eca6238b2f94b4fcebc8457ff027a4a9bb8607c0689636b9ef4649d76be6ac48` | alle drei ungestarteten Folgeproben abgeschlossen |

Vor dem ersten Plan bestanden 46 Offline-Tests, nach der Kalibrierungskorrektur 48. 54 ursprüngliche und 84 Folge-Ausführungsartefakte sowie 201 aktuelle gebundene Quellen wurden kontrolliert. Der ursprüngliche Codezustand ist durch Commit `dea833b` und einen geprüften privaten Snapshot erhalten; die Korrektur steht in `bd95751`. Frühere Flint-/Ripple-Versuche, die Mini-Historienkorrektur und die Sechs-Modell-Auswertung blieben unverändert.

Mein Vorschlag für die gemeinsame Profilauswahl ist **262.144 Kontext, Hersteller-Sampling, Thinking an und die neue Mini-Historienregel**. Damit steht mehr Platz für lange Verläufe zur Verfügung; die tatsächliche lange Verarbeitung kann auf diesem Rechner viele Minuten kosten. Kurze Eingaben werden durch ein größeres verfügbares Fenster nicht automatisch besser. Pi, Mirror und Vibe wurden bisher bei 131.072 geprüft; ihre Anbindung an das neue Vergleichsprofil ist vor einem späteren vollständigen Lauf gesondert festzuhalten und zu prüfen. Auch Referenzvergleiche müssen die geänderte Mini-Historienregel berücksichtigen.

Die [JSON-Zusammenfassung](flint-context-qualification-v0.1.json) enthält Prüfungen, genaue Zeiten, Tokenzahlen und Prüfsummen. Private Quellnotizen, Antworten, Thinking und Prozessbelege bleiben lokal. Es wurde nichts heruntergeladen oder veröffentlicht.
