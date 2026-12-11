# Flint 1.1: technische Vorbereitung und Speicherstopp

Stand: 8. Dezember 2026. **Die Flint-Anbindung ist implementiert und offline geprüft. Der erste Live-Versuch wurde beim Laden wegen erhöhten Speicherdrucks abgebrochen. Es gibt noch keine Modellantwort, keine erfolgreiche Live-Qualifikation und keine Qualitätsbewertung.**

## Installierte Variante und Einstellungen

Geprüft wurde die Vorbereitung für `flint-1.1:40b-a2b-nvfp4` mit MLX/NVFP4, Ollama 0.40.17 und 23.560.499.719 Bytes Modelldateien. Digest: `6b0c6f02bb3add72ad2a0e115330ae885cb6288971c962a184d32a8f11fb7c52`.

Temperatur 1,0, top_p 0,95 und top_k 20 entsprechen sowohl den installierten Parametern als auch den [Herstellerempfehlungen](https://huggingface.co/RecursiveSI/flint-v1.1). Für die technische Bedingung wurde der unveränderte Assistant-Prompt ohne Thinking-Prefill gewählt; das Modell entscheidet selbst, ob es Reasoning erzeugt. Flint unterstützt zusätzlich optionale boolesche Thinking-Prefills, die hier nicht verwendet werden. Grundlage ist der [Renderer der installierten Ollama-Version](https://github.com/ollama/ollama/blob/v0.40.17/model/renderers/flint.go). Ein endgültiges Leistungsprofil wurde noch nicht gemeinsam ausgewählt.

Gelieferte Denk- und Werkzeughistorie bleibt erhalten. Falls ein Harness zurückgegebenes Reasoning nicht erneut mitsendet, ergänzt die Anbindung es nicht eigenständig. Die tatsächliche Wiederverwendung ist vor einem späteren Leistungsvergleich zu untersuchen; die Herstellerempfehlung verlangt das Erhalten von `reasoning_content`.

## Ergebnis des Live-Versuchs

| Merkmal | Befund |
|---|---|
| Vorbereitung | `preparation-20261208T184230Z` |
| Plan-SHA256 | `fdb207dfc2848938de896c9708c6618c7a5569383846f6971316632c4443c70e` |
| Erste Probe | `r01`, Tokenzählung/Renderer-Abgleich |
| Beginn des Workers | 2026-12-08, 18:44:53 UTC / 19:44:53 MEZ |
| Angefragter Kontext | 131.072 Tokens; tatsächlich geladener Kontext nicht bestätigt |
| Stopp nach | 5,83 Sekunden |
| Auslöser | macOS-Speicherdruck von normal (1) auf Warnstufe (2) |
| Generierungsanfragen / Modellantworten | 0 / 0 |
| Mini, Pi, Mirror, Vibe | jeweils nicht gestartet |
| Nachkontrolle | Modellliste leer, eigene Worker beendet, kein MLX-Runner mehr |

Das frische 30-Sekunden-Gate vor der Probe bestand: kein geladenes Modell und keine erkannten blockierenden Verbraucher. Beim anschließenden Aufbereiten des Prompts begann Ollama mit dem Laden von Flint. Die Überwachung verlangt durchgehend normalen Speicherdruck und brach beim ersten beobachteten Warnzustand ab. Die 60-Minuten-Sicherheitsgrenze wurde nicht erreicht.

Gespeichert ist eine Render-Anfrage mit `_debug_render_only: true`. Es gibt keine Render-Antwort, keine an die Generierung weitergereichte Anfrage und keinen Nachweis des tatsächlich geladenen Kontexts. Die Swap-Belegung blieb zwischen dem ersten Monitorwert und dem Stopp bei 37.496,44 M laut `vm.swapusage`. Historischer Swap allein ist kein Nachweis aktuell kritischen Speicherdrucks.

Ollama meldete beim Start 64 GiB Gesamtspeicher und 8,1 GiB freien Systemspeicher. Diese Momentaufnahme ist keine vollständige Messung des zurückgewinnbaren Speichers. Die Serverlogs zeigen danach die durch den Abbruch ausgelöste Meldung `context canceled` und den beendeten MLX-Runner. Ein Out-of-Memory-Fehler wurde nicht nachgewiesen. Auch die grundsätzliche Lauffähigkeit auf einem Mac mit 64 GiB bleibt offen.

Die nachgelagerte Diagnose bestätigte normalen Speicherdruck, eine leere Ollama-Modellliste und keinen MLX-Runner. Das separate Watchdog-Feld `backend_cancellation_verified` blieb `false`; die Bereinigung ist durch die Modell-/Prozessprüfungen und Servermeldungen belegt.

## Implementierung, Prüfung und weiteres Vorgehen

Die additive Anbindung liegt in `local_llm_benchmark/flint_profile.py` und `local_llm_benchmark/flint_qualification.py`. Der Offline-Testlauf erfasste 64 Tests: 63 bestanden, ein Opt-in-Test wurde übersprungen; dabei wurde kein Modell geladen. Implementierungs-Checkpoint: lokaler Commit `1062b95`.

Geplant waren fünf kurze Proben mit höchstens 15 Generierungsanfragen insgesamt: ein Ausgabetoken zum Tokenzählungsabgleich, zwei Mini-Aufrufe und je höchstens vier Aufrufe mit Pi, Mirror und Vibe zum Lesen einer Datei mit einem frischen Prüfwert. Je Probe gelten 60 Minuten, kein Token-Gesamtlimit, ein frisches Ressourcengate und anschließendes Entladen. Der erste Fehler beendet den Plan; es gibt keine automatische Wiederholung oder Änderung der Einstellungen. Es wurde keine Suite-Aufgabe gestartet und nichts heruntergeladen.

Die Ausführung ist eingefroren. Beide früheren Ripple-Versuche und die bisherige Sechs-Modell-Auswertung wurden gegen ihre eingefrorenen Prüfsummen kontrolliert und bleiben unverändert. Dieses Ressourcenereignis erhält keinen Qualitätswert null und wird nicht in die Modellrangfolge aufgenommen.

Ein weiterer Versuch sollte erst nach veränderten Speicherbedingungen als neue Bedingung geplant werden, beispielsweise nach dem Schließen unnötiger Anwendungen oder einem Neustart durch den Nutzer. Der unveränderte Versuch wird nicht erneut ausgeführt. Fremde Anwendungen und Systemdienste wurden nicht beendet.

Die maschinenlesbare Zusammenfassung steht in [flint-technical-preparation-v0.1.json](flint-technical-preparation-v0.1.json). Private Anfragen, Prozessdaten und Logs bleiben im lokalen Studienverzeichnis. Es wurde nichts veröffentlicht.
