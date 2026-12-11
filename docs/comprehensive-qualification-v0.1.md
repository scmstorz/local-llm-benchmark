# Technische Anbindung der sechs Startprofile

Stand: 30. November 2026. Der Eigentümer bestätigte die vorgeschlagenen Profile
und beauftragte technische Anbindung und begrenzte Harness-Proben. Der große
Vergleichslauf ist davon getrennt.

## Additive Implementierung

`comprehensive_runtime.SixProfileBinding` verwendet für Qwen, Inkling und Bolt
weiterhin unverändert den bisherigen Binding-Code. Offline wird geprüft, dass
native und OpenAI-Anfragen einschließlich Audit identisch bleiben.

Gemma bekommt dieselbe bisherige History-Regel nun auch im nativen Pfad:
Reasoning aus früheren Antworten wird entfernt; vom Harness mitgeliefertes
Reasoning eines aktuellen Werkzeugaufrufs wird behalten. Für Ornith wird
mitgeliefertes natives Reasoning wie im bisherigen OpenAI-Pfad in die durch das
Modelltemplate erwarteten `<think>`-Tags kodiert. Fehlendes Reasoning wird nicht
erfunden, mehrdeutige doppelte Tags werden abgewiesen. Keine alte Quelldatei
oder Messung wird dafür geändert.

Der neue praktische Direktadapter sendet exakt die vorhandenen sichtbaren
System-/Brief-/Quellen-Nachrichten. Referenz, Rubrik und Judge-Anweisungen
bleiben beim Evaluator. Eine Antwort benötigt genau einen Modellaufruf;
Inhalte werden gespeichert, nicht automatisch für korrekt erklärt.

`comprehensive_run` ist ein eigener Controller für die 399 noch fehlenden
Plätze. Er nimmt keine der 117 übernommenen alten Zellen in seine Ausführung
auf. Eine große Ausführung benötigt den nach den Proben vorbereiteten genauen
Plan, eine dazu passende Eigentümerentscheidung und ein daran gebundenes,
eingefrorenes gemeinsames Bewertungsprotokoll. Technische Probe-Autorisierung
kann diesen Lauf nicht starten. Begonnene Versuche werden nie automatisch
wiederholt. Äußere Unterbrechungen aus alten Läufen bleiben unverändert erhalten.

## Begrenzte Live-Proben

Jeweils Gemma 4, Nemotron Lightning und Ornith 1.5:

| Probe | Versuche | Maximale Generierungen je Versuch | Nachweis |
|---|---:|---:|---|
| Tokenzählung / Kontext | 3 | 1 | absichtlich nur ein Ausgabetoken; tatsächliche Residency 131.072 und exakte Promptzählung |
| Mini | 3 | 2 | vorhandener Systemprompt, Schema und Parser: Datei lesen, dann Nonce im Finish |
| Pi | 3 | 4 | echter nativer Leseaufruf, Nonce im Toolresultat und finaler Antwort |
| Mirror | 3 | 4 | wie Pi, mit installiertem nativen Harness |
| Vibe | 3 | 4 | wie Pi, mit dem bereits qualifizierten absoluten Dateipfad-Hinweis |
| **Gesamt** | **15** | **höchstens 45 insgesamt** | |

Die Nonce steht nur in der neu angelegten Datei, nicht im Aufgabenprompt.
Bei CLIs werden vor der Generierung OS-Verbote für private Dateien,
Arbeitsdateiänderungen, direkten Ollama-Zugriff und externes Netz geprüft.
Die Modellanfragen laufen ausschließlich über den gebundenen lokalen Gateway.
CLI-UI-Einstellungen wie `--thinking off` bestimmen nicht die Modellsteuerung:
entscheidend ist das nachweislich weitergereichte native Thinking-Profil.

Gemma: Thinking an, Temperatur 1,0/top_p 0,95/top_k 64.
Lightning: Thinking an, 1,0/0,95, sonstige Parameter gemäß bisherigem Profil.
Ornith: Thinking an, 0,6/0,95/20 und bisherige Replay-Kodierung.
Alle Proben: Seed 42, 131.072 Kontext pro Anfrage, tatsächlich verbleibender
Kontext als Ausgabegrenze, kein Token-Gesamtlimit. Nur die drei ausdrücklich
technischen Ein-Token-Proben verwenden ein Ausgabelimit von einem Token; sie
dürfen mit `length` enden und erhalten keine Qualitätsbewertung.

Wie vereinbart gilt eine unabhängige Sicherheitszeit von höchstens 60 Minuten
je ganzem Versuch. 15 Stunden ist damit die addierte theoretische Höchstgrenze,
keine Laufzeitprognose. Die geplanten Aufgaben sind kleine technische Lesezyklen.
Mirror behält sein natives Limit von 600 Sekunden je Anfrage.

Exakte Modell-Digests, Ollama 0.40.17, lokale Tokenizer-Artefakte beziehungsweise
der konkrete GGUF-Runner und die installierten Harness-Identitäten werden
gebunden. GGUF-Metadaten werden begrenzt gelesen und gehasht, nicht die großen
Gewichtstensoren erneut vollständig eingelesen. Tokenzählung und tatsächlich
gemeldete Backend-Nutzung müssen bei jeder abgeschlossenen Anfrage passen.

Die erste fehlgeschlagene technische Grenze stoppt diese Vorbereitung. Kein
automatischer Retry, keine stillschweigende andere Thinking-Stufe, kein neuer
Prompt nach einem Fehlschlag ohne getrennte dokumentierte Bedingung.
Prozessbaum-Cleanup, Entladen nur des eigenen gebundenen Modells und ein leerer
Backend sind Voraussetzung für den nächsten Versuch. Fremde Last stoppt den Lauf.

Ein Bestehen belegt diese kleinen Lesezyklen, Kontrollweitergabe und tatsächliche
Kontextkonfiguration. Es belegt weder Qualität auf den 25 Aufgaben noch die
Stabilität eines vollständig gefüllten 131.072-Token-Fensters, alle Werkzeuge,
Kompression oder einen störungsfreien langen Benchmark-Lauf.
