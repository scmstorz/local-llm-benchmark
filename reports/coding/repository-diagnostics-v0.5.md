# Was bei Flint schiefging und was wir korrigiert haben

27. Dezember 2026 · [Messung v0.4](coding-harness-comparison-v0.4.md) · [Diagnosedaten](repository-diagnostics-v0.5.json) · [Drei neue Aufgaben](../../tasks/coding/track-b/repository-cases-v0.2.md)

**Flints 7 von 30 bestandenen Versuchen bleiben der Befund für das damalige Gesamtsystem.** Wir können inzwischen zeigen, dass unsere Anbindung brauchbare Werkzeuganfragen blockierte. Zugleich lieferte Ollama mit dem Flint-Paket bei zwei wiederholten Anfragen auch ohne unseren Harness einen Parserfehler. Welchen Anteil die verschiedenen Ursachen am Gesamtergebnis haben, lässt sich daraus nicht berechnen.

## 1. Was jetzt anders läuft

| Schnittstelle | Beobachtung in v0.4 | Änderung und Prüfung |
|---|---|---|
| [Gemeinsames Gateway](../../local_llm_benchmark/core_profile_gateway.py) | 17 Antworten mit HTTP 409 bei Mirror und Vibe. Die nächste Anfrage kam, während die vorige noch protokolliert wurde oder laut Zeitstempel kurz vor dem Ende stand. | Im kontrollierten Test löste das blockierte Speichern nach dem Antwortende den Fehler aus. Jetzt darf genau eine Folgeanfrage bis zu zwei Sekunden auf das Speichern warten, begrenzt durch die Restzeit. Eine zweite wartende Anfrage und parallele Generierungen werden weiterhin abgewiesen. |
| [OpenCode](../../local_llm_benchmark/opencode_tools.py) | In c042, c077 und c093 wurden unterschiedliche gesperrte Pfade für die CLI zu identischen leeren Argumenten. OpenCode meldete eine Schleife. | Aus Werkzeug und Argumenten wird ein stabiler Prüfwert. Das Werkzeug erhält keine ausführbaren Argumente. Im Test mit OpenCode 1.19.0 gelangen vier unterschiedliche Ablehnungen, ein erlaubter Lesezugriff und die Abschlussantwort. Der separate Test für echte Wiederholungen bestand ebenfalls. |
| [Vibe](../../local_llm_benchmark/repository_tools.py) | Bei Flint enthielten 66 abgelehnte Änderungsaufrufe den gleichen Pfad in zwei Feldern. | Bei identischen Zeichenketten entfällt das überzählige Feld `path`. Alle vorhandenen Pfad- und Schreibregeln gelten weiterhin. Vibe änderte im Test mit synthetischer Modellantwort die erlaubte Datei. Widersprüche und unzulässige Pfade blieben gesperrt. |
| [Mini](../../local_llm_benchmark/coding_harness_study.py) | Mini erwartet eine JSON-Aktion. In c013 enthielt eine Antwort 16.862 native Werkzeuganforderungen. | Beim ersten unerwarteten nativen Werkzeugereignis oder der spezifischen GLM-Parserfehlermeldung endet der Versuch als `protocol_failure`. Er zählt als Fehlschlag. Keine Ausführung oder automatische Wiederholung. Bei sauberem Abschluss kann die Suite fortfahren. Fehler der Infrastruktur und Sicherheitsstopps pausieren sie weiterhin. |

Der kontrollierte 409-Test zeigt einen möglichen Mechanismus. Er beweist weder den Ablauf jedes historischen Fehlers noch den Erfolg der betroffenen Aufgaben unter neuen Bedingungen. Auch die Mini-Sicherung beendet nur diesen konkreten Fehlertyp. Sie repariert den Parser selbst nicht.

## 2. Flint unter dem Mikroskop

### Mini direkt an Ollama

Wir haben fünf frühere Fehleranfragen und eine erfolgreiche Kontrollanfrage aus den gespeicherten Verläufen einzeln an Ollama übergeben. Die [Probe](../../scripts/flint_mini_diagnostic.py) prüft vorab die Prüfsummen von Plan und Anfragen. Unverändert blieben Nachrichten, Schema, Sampling und jeweiliger Seed. Keine nativen Werkzeuge waren angeboten. Kein generierter Aufruf wurde ausgeführt.

Modell `flint-1.1:40b-a2b-nvfp4`, Ollama 0.40.25, Thinking an, 262.144 Kontexttokens, Temperatur 1, top_p 0,95, top_k 20. Die [JSON-Datei](repository-diagnostics-v0.5.json) enthält Paket- und Anfrageprüfsummen sowie die einzelnen Beobachtungen.

| Versuchs-ID / Anfrage | Ursprünglicher Befund | Erster neuer Aufruf | Native Anforderungen | Sekunden |
|---|---|---|---:|---:|
| c013 / 1 | Gültige Aktion, Kontrolle | Gültige Aktion | 0 | 4,36 |
| c061 / 1 | GLM-Parserfehler | Gültige Aktion | 0 | 1,85 |
| c029 / 3 | GLM-Parserfehler | GLM-Parserfehler | 1 | 1,50 |
| c045 / 19 | GLM-Parserfehler | Diagnosegrenze erreicht | 0 | 180,01 |
| c100 / 10 | GLM-Parserfehler | GLM-Parserfehler | 102 | 10,96 |
| c116 / 9 | GLM-Parserfehler | Gültige Aktion | 0 | 5,64 |

**Erste Wiederholung der fünf Fehlerfälle** — zwei Parserfehler, zwei syntaktisch gültige Aktionen und ein abgebrochener Aufruf. Bei c100 trat dieselbe Fehlerklasse mit einem anderen Detail auf. Die Kontrollanfrage c013 / 1 hatte dieselben Nachrichten wie c061 / 1 bei unterschiedlichem Seed. Sie ist eine frühe gültige Anfrage aus c013. Den späteren Ausreißer mit 16.862 Anforderungen haben wir gezielt nicht erneut erzeugt.

**Zusatzprobe** — Die von uns für die Diagnose gewählten 180 Sekunden waren bei c045 kürzer als die rund 196 Sekunden im Original. Nach dem Stopp erhöhten wir das Limit für die beiden noch offenen Anfragen und eine zusätzliche Wiederholung von c045 auf 600 Sekunden. c045 lieferte dann nach 21,41 Sekunden eine gültige Aktion. Der erste Stopp bleibt sichtbar. Damit gab es sieben Generierungen für sechs verschiedene Eingaben. Beide Probeabläufe endeten mit entladenem Modell.

Die Fehler sind bereits in Ollamas Antwortstrom sichtbar. Für eine Trennung zwischen Modellverhalten, Vorlagenverarbeitung und Parser fehlt die Ausgabe vor der Verarbeitung durch Ollama. Ein gültiges Aktionsformat sagt nichts darüber aus, ob der nächste Schritt sinnvoll gewesen wäre. Die sechs gezielt ausgewählten Eingaben eignen sich nicht zur Schätzung einer allgemeinen Fehlerrate.

### Vibe ohne neue Generierung

Der [Auswerter](../../scripts/repository_diagnostics.py) liest je Versuch den letzten wiederhergestellten Modellverlauf und prüft die dort sichtbaren Änderungsanfragen erneut gegen die Zugriffsregeln. Er führt keine der Änderungen aus. Hilfsdateien können enthalten sein.

| Versuch | Änderungsanfragen | Früher gesperrt | Davon mit gleichem Pfad doppelt | Jetzt durch die Pfadprüfung | Davon mit allen Pflichtfeldern |
|---|---:|---:|---:|---:|---:|
| c007 | 20 | 20 | 15 | 14 | 14 |
| c023 | 15 | 15 | 12 | 12 | 12 |
| c058 | 18 | 18 | 13 | 13 | 10 |
| c074 | 0 | 0 | 0 | 0 | 0 |
| c090 | 22 | 18 | 13 | 13 | 13 |
| c106 | 18 | 16 | 13 | 10 | 10 |
| **Summe** | **93** | **87** | **66** | **62** | **59** |

25 der 87 früher abgewiesenen Aufrufe bleiben gesperrt. Alle sechs zuvor zugelassenen Änderungen passieren die Pfadprüfung weiterhin. Bei drei neu zulässigen Anfragen fehlte noch ein Pflichtfeld. Selbst vollständige Argumente garantieren keinen passenden Suchtext und keinen funktionierenden Code. Zudem hätte eine einzige erfolgreiche Änderung den weiteren Verlauf bereits verändert.

## 3. Neue Aufgaben und Stand der Prüfung

Das [Aufgabenpaket v0.2](../../tasks/coding/track-b/repository-cases-v0.2.md) umfasst einen Konflikt in einem Texteditor, einen Kalenderimport und die Veröffentlichung eines belegten Dossiers. Alle drei Referenzlösungen bestehen zusammen 12 öffentliche und 28 verdeckte Tests. Zwölf gezielt fehlerhafte Varianten bestehen die öffentlichen Tests und scheitern jeweils an den verdeckten.

Mit synthetischen Modellantworten wurden alle 15 Kombinationen aus drei Aufgaben und fünf Harnesses lokal geprüft. Hinzu kamen bei OpenCode die frühere Pagination-Aufgabe, ein Zeitlimit und eine echte Wiederholungsschleife sowie neun separate Transportprüfungen für Pi, Mirror und Vibe. Die Prüfungen zeigen, dass die Werkzeuge erreichbar sind und die unveränderten Ausgangsprojekte abgewiesen werden. Welche Kombinationen die Aufgaben lösen, wurde noch nicht gemessen.

Die Entwicklungsversion schreibt in einen eigenen Ergebnisordner für v0.5. Die bisherigen 120 Wertungen bleiben unverändert. Für eine weitere Leistungsmessung sollten wir den geprüften Stand festschreiben, die Vorprüfungen auf diesem Stand wiederholen und eine separate, von der Wertung ausgeschlossene OpenCode-Probe ausführen. Für die Wirkung der Reparaturen sind dieselben alten Aufgaben mit Kontrollversuchen nötig. Für eine neue Rangfolge brauchen alle Kandidaten dieselben neuen Aufgaben unter den gleichen Werkzeugregeln. Ergebnisse beider Fragestellungen bleiben getrennt.

### Lokale Nachprüfung ohne Modellstart

Im abschließenden gemeinsamen Durchgang bestanden alle 100 Regressionstests in 111 Sekunden. Die Tests umfassen auch die bestehenden Harnesses, die frühere Auswertung und die Überwachung. Die 40 öffentlichen und verdeckten Testfälle der Aufgaben sind eine eigene Zählung. Der Entwicklungstest verwendete die installierten CLIs auf macOS mit aktivierter Isolation. Die Protokolle stammen aus der Arbeitskopie vor einem neuen Commit.

```sh
python3 -B -m scripts.flint_mini_diagnostic check
python3 -B -m scripts.repository_diagnostics | cmp - reports/coding/repository-diagnostics-v0.5.json
```

Dafür sind die privaten Protokolle von v0.4 und die lokalen Prüfbelege erforderlich. Der Export enthält keine Nachrichten, Quelltexte aus den Modellantworten oder lokalen Benutzerpfade. Die wichtigsten Regressionstests liegen in [Gateway](../../tests/test_gateway_handoff.py), [Werkzeugverhalten](../../tests/test_repository_recovery.py), [Diagnose](../../tests/test_repository_diagnostics.py) und [Aufgaben](../../tests/test_repository_challenges.py).
