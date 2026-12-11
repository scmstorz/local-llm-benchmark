# Ripple: technische Vorbereitung und Speicherstopps

Stand: 8. Dezember 2026. **Die Anbindung ist implementiert und offline geprüft; die Live-Qualifikation ist wegen Speicherdruck unterbrochen. Es liegen keine Antworten und keine Qualitäts- oder Harness-Ergebnisse für Ripple vor.** Der bisherige Vergleich der sechs Modelle bleibt unverändert.

## Modell und technische Einstellungen

Installiert ist `ripple-preview:65b` mit MLX/NVFP4, 45.759.479.234 Bytes an Modelldateien und Ollama 0.40.17. Modelldigest: `0e919750fcf07a5105d7655097b031002d6456ec2d29cebc9b54d24dd92c53f5`.

Ripple entscheidet selbst, ob es Reasoning ausgibt. Der Renderer dieser Ollama-Version bietet keinen wirksamen Schalter für Thinking oder Reasoning-Stufen. Die neue Anbindung berücksichtigt dies und erhält vorhandene Denk- und Werkzeughistorie. Grundlage ist der [Ripple-Renderer in Ollama 0.40.17](https://github.com/ollama/ollama/blob/v0.40.17/model/renderers/ripple.go).

Für die technischen Proben waren Temperatur 0,8, top_p 0,9 und top_k 40 vorgesehen, entsprechend den [Ollama-Standardwerten dieser Version](https://github.com/ollama/ollama/blob/v0.40.17/api/types.go). Das installierte Modell enthält keine anderen Sampler-Vorgaben. Diese Startwerte sind **kein gemeinsam ausgewähltes Leistungsprofil**. Die Auswahl für einen späteren Vergleich steht noch aus.

## Zwei getrennte Bedingungen

| Bedingung / Vorbereitung | Angefragter Kontext | Beginn der ersten Probe (UTC) | Bis zum Stopp | Grund | Generierungen angefordert |
|---|---:|---|---:|---|---:|
| `preparation-20261208T171559Z` | 131.072 | 17:33:37 | 5,72 s | Speicherdruck 1 → 2 | 0 |
| `capacity-16384-20261208T173937Z` | 16.384 | 17:40:32 | 5,77 s | Speicherdruck 1 → 2 | 0 |

Beide Bedingungen bestanden zunächst die frische 30-Sekunden-Prüfung auf fremde Verbraucher und geladene Modelle. Anschließend begann Ollama beim Aufbereiten des Prompts mit dem Laden von Ripple. Die vorsichtige Überwachung verlangt durchgehend normalen macOS-Speicherdruck (Stufe 1) und brach beim Wechsel auf Warnstufe 2 ab. Die Sicherheitszeit von 60 Minuten war nicht ausgeschöpft.

In beiden Fällen wurde ausschließlich die Render-Anfrage mit `_debug_render_only: true` erreicht. Es entstand weder eine Render-Antwort noch eine an die Generierung weitergereichte Anfrage oder eine Bestätigung des tatsächlich geladenen Kontexts. Die Kontextwerte in der Tabelle sind daher angefragte, nicht erfolgreich qualifizierte Werte. Beim zweiten Versuch stieg die globale Swap-Belegung zwischen den beiden Messpunkten um 865,75 M laut `vm.swapusage`. Diese Systemmessung isoliert den Beitrag einzelner Prozesse nicht.

Die Versuche wurden getrennt geplant und eingefroren; der zweite war eine ausdrücklich dokumentierte Kapazitätsprobe mit dem installierten Standardkontext. Die strenge Speicherregel blieb gleich. Kein begonnener Versuch wurde erneut ausgeführt.

Das Ergebnis belegt **einen frühen Ressourcenstopp unter den damaligen Speicherbedingungen**. Es belegt weder einen Out-of-Memory-Fehler noch, dass die Variante auf einem Mac mit 64 GiB grundsätzlich nicht laufen kann. Ein geringerer Kontext konnte die beiden beobachteten Ladeabbrüche nicht verhindern; der Einfluss des Kontexts ist damit nicht abschließend bestimmt.

## Umfang und Prüfung

Die additive Anbindung in `local_llm_benchmark/ripple_profile.py` und `local_llm_benchmark/ripple_qualification.py` unterstützt native und OpenAI-kompatible Anfragen, Tokenzählung, kontrollierte Profile und protokollierte Werkzeughistorie. 77 Offline-Tests wurden erfasst: 76 bestanden, ein ausdrücklich einzuschaltender CLI-Test wurde übersprungen. Dieser Testlauf erzeugte keine Modellantworten und ersetzt die ausstehende Live-Prüfung nicht. Implementierungsstand vor den Proben: lokaler Commit `736f2a9b0bce62cc070412191150db328e8a9536`.

Pro Bedingung waren fünf Proben vorgesehen: Tokenzählung/Renderer-Abgleich mit einem Ausgabetoken, Mini sowie Dateilesen mit Pi, Mirror und Vibe. Obergrenze: insgesamt höchstens 15 Generierungsanfragen über die beiden Bedingungen, 60 Minuten je Probe, kein Token-Gesamtlimit. Die erste Probe wurde jeweils unterbrochen; die vier Werkzeugproben wurden jeweils nicht gestartet. Keine Suite-Aufgabe wurde ausgeführt.

Nach beiden Stopps waren die beobachteten eigenen Prozesse beendet und Ollamas Modellliste leer. Die anschließende Prozessprüfung fand keinen MLX-Runner mehr. Der separate Watchdog-Wert `backend_cancellation_verified` blieb `false`; die Belege für das Aufräumen sind die nachgelagerten Modell- und Prozessprüfungen sowie die Servermeldungen zum beendeten Runner.

## Nächster Schritt

Ein weiterer Versuch braucht eine veränderte Speicherlage und eine neue, vorab festgehaltene Bedingung. Vorrangig bietet sich dieselbe installierte Variante nach Freimachen von RAM an. Ein Neustart oder das Beenden fremder Anwendungen bleibt eine Entscheidung des Nutzers.

Alternativ listet Ollama eine [GGUF-Variante mit ungefähr 39 GB](https://ollama.com/library/ripple-preview/tags). Eine andere Quantisierung und ein anderer Backend-Pfad wären ein eigenes Modellprofil mit neuer technischer Prüfung; sie dürfen die jetzige Variante nicht stillschweigend ersetzen. Es wurde nichts heruntergeladen.

Die maschinenlesbare Zusammenfassung steht in [ripple-technical-preparation-v0.1.json](ripple-technical-preparation-v0.1.json). Private Render-Anfragen, Prozessdaten und Serverlogs bleiben unter dem lokalen Studienverzeichnis. Die bestehenden Studienartefakte und beide Ripple-Ausführungen wurden gegen ihre eingefrorenen Prüfsummen kontrolliert.
