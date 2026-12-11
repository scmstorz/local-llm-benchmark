# Mini: Reasoning-Weitergabe korrigiert und mit Flint geprüft

Stand: 8. Dezember 2026. **Die neue, ausdrücklich aktivierte Mini-Historienregel erhält zurückgegebenes Thinking. Alle 74 Offline-Tests sowie die kurze Live-Probe mit Flint bestanden.** Die früheren Mini-Kernel und ihre Standardsemantik bleiben unverändert; die neue Regel ist eine separate Bedingung für neue Controller-Läufe.

## Änderung

Im vorherigen Flint-Test fehlten die 27 Zeichen Thinking der ersten Antwort beim zweiten Mini-Aufruf. Die neue Policy `mini-native-thinking-history-v0.1` übernimmt dieses Feld getrennt von der sichtbaren JSON-Aktion. Zeichen, Unicode und Zeilenumbrüche bleiben exakt erhalten; nur die sichtbare JSON-Antwort wird als Aktion ausgeführt.

Für die tatsächlichen Mini-Aufrufketten ergänzt eine ausdrücklich aktivierte Komposition die nächste Assistant-Nachricht aus dem vorhandenen, anhand seiner Prüfsumme kontrollierten Modellstream. Sie kontrolliert auch Antwort und Nachrichtenbezug und hält die Prüfsummen von gespeicherter Historie und Folgeanfrage konsistent. Die Policy-ID und Implementierungs-Prüfsumme stehen im neuen Run-Datensatz; die Herkunft des Thinking wird pro weitergegebenem Zug protokolliert. Der Gateway ergänzt keine fehlende Historie.

Bestehende Läufe ohne passende Policy-Markierung werden innerhalb der neuen Komposition vor dem nächsten Modellaufruf oder der nächsten Aktion abgewiesen. Ohne ausdrücklich gewählte Komposition bleibt die bisherige Semantik erhalten. Die [Dokumentation](../docs/mini-reasoning-history-v0.1.md) beschreibt Aktivierung und Grenzen.

## Prüfung

Die Offline-Tests durchliefen echte Mini-Start-/Call-/Step-Ketten mit einem simulierten Modellclient für Coding, Logs und Dokumente, einschließlich mehrerer aufeinanderfolgender Aktionen. Geprüft wurden exakte Thinking-Weitergabe, gespeicherte Folgeanfragen und Prüfsummen, leeres Thinking, fehlerhafte Streams, Manipulationsschutz, unveränderte Standardsemantik, Ablehnung unmarkierter Läufe ohne Änderung ihrer Dateien sowie Wiederherstellung der ursprünglichen Funktionen nach Verlassen der Komposition. Insgesamt bestanden 74 Tests, ohne Modellgenerierung.

Die anschließende neue Live-Bedingung `preparation-20261208T194314Z` verwendete dieselbe Mini-Aktionsschematik, denselben Systemprompt und denselben Lese-/Finish-Auftrag wie die vorherige technische Flint-Probe. Ein frischer Datei-Prüfwert verhindert eine Antwort aus dem Prompt allein. Die einzige beabsichtigte Änderung an der Gesprächshistorie ist die Thinking-Weitergabe. Die Live-Probe nutzt dieselbe Historienfunktion, die auch die korrigierten echten Mini-Aufrufketten verwenden.

| Prüfung | Ergebnis |
|---|---|
| Datei tatsächlich lesen und Prüfwert korrekt mit `finish` zurückgeben | bestanden |
| Erstes Thinking nicht leer | 27 Zeichen |
| Thinking im zweiten Client-Request exakt erhalten | bestanden |
| Thinking im tatsächlich an Ollama gesendeten Request exakt erhalten | bestanden |
| Thinking im gerenderten Ollama-Prompt als eigener Abschnitt enthalten | bestanden |
| Tatsächlich geladener Kontext bei beiden Aufrufen | 131.072 Tokens |
| Workspace unverändert, keine Schreib-/Testaktionen | bestanden |
| Modellaufrufe | 2 von höchstens 2 |
| Speicherdruck | durchgehend normal, Stufe 1 |
| Entladung und eigene Prozessbereinigung | bestanden |

Der Worker benötigte rund 10 Sekunden einschließlich Modellladen und Einrichtung. Mit der frischen 30-Sekunden-Vorkontrolle dauerte die Ausführung rund 40,4 Sekunden. Die erste Anfrage hatte 298 Eingabetokens und 19 Ausgabetokens, die zweite 404 und 126. Diese kurzen technischen Verläufe sind kein Geschwindigkeits- oder Qualitätsbenchmark.

## Modell, Belege und Grenzen

Verwendet wurde `flint-1.1:40b-a2b-nvfp4` mit MLX/NVFP4, Ollama 0.40.17 und Digest `6b0c6f02bb3add72ad2a0e115330ae885cb6288971c962a184d32a8f11fb7c52`. Unverändert: Temperatur 1,0, top_p 0,95, top_k 20, Publisher-Default ohne ausdrücklich gesetzten Thinking-Prefill, 131.072 Kontext, maximal 60 Minuten und kein Token-Gesamtlimit. Die neue Probe wurde vorab auf zwei Generierungen begrenzt; es gab keine automatische Wiederholung.

Plan-SHA256: `3ac4eec97703ed55bf987be71a82f7db1b65d7cf145d40a71c769b18f65e2ab1`. Lokaler Implementierungs-Checkpoint: `fc75973`. 40 Ausführungsartefakte und 189 gebundene Quellen wurden kontrolliert. Zusätzlich blieben der vorherige erfolgreiche Flint-Versuch, alle vorherigen Ressourcenstopps und die Sechs-Modell-Auswertung anhand ihrer eingefrorenen Prüfsummen unverändert. Nach Abschluss war Ollamas Modellliste leer, der Speicherdruck normal und kein MLX-Runner mehr aktiv.

Die Korrektur beweist die exakte Weitergabe in diesem kurzen Live-Verlauf und den offline geprüften Aufrufketten. Eine allgemeine Verbesserung der Antwortqualität, der Nutzen bei jeder Aufgabe oder die Berücksichtigung nativen Thinkings durch andere Modell-Renderer wurden damit nicht nachgewiesen. Modellabhängige Historiencodierungen müssen im jeweiligen Profil geprüft werden.

Vor einem Leistungsvergleich sind das endgültige Flint-Profil und die neue Mini-Bedingung gemeinsam festzulegen. Vergleiche mit Referenzmodellen müssen die geänderte Historienbedingung berücksichtigen; ältere Ergebnisse dürfen nicht stillschweigend als unter derselben Bedingung entstanden behandelt werden. Ein vollständiger Vergleich wurde nicht gestartet.

Die [JSON-Zusammenfassung](mini-reasoning-history-qualification-v0.1.json) enthält Prüfungen, Tokenzahlen und Prüfsummen. Private Modellantworten, Reasoning, Prüfwerte und Prozessdaten bleiben lokal. Es wurde nichts heruntergeladen oder veröffentlicht.
