# Drei Aufgaben für den Harness-Vergleich

**Stand 26. Dezember 2026.** Die Aufgaben sind lokal geprüft. Es liegen noch keine Modellergebnisse vor. Das [Verzeichnis mit Prüfsummen](repository-cases-v0.1.json) hält diese Erweiterung getrennt von den bisherigen 86 Positionen je Modell.

## Was muss das Modell leisten?

| Auftrag | Beispiel für einen leicht übersehenen Fehler | Öffentliche Tests | Versteckte Tests |
|---|---|---:|---:|
| [Git-Konflikt beim Newsletterversand lösen](../dev/bulletin-merge/TASK.md) | Nach dem ersten Stapel wird dieselbe Adresse unter einer zweiten Kundennummer nochmals angeschrieben. | 4 | 9 |
| [Fehlbestände nach einem Importabbruch untersuchen](../dev/stockroom-replay/TASK.md) | Das Lager hat die Buchung bereits gespeichert. Geht die Bestätigung verloren, verbucht der neue Prozess dieselbe Lieferung erneut. | 5 | 12 |
| [Öffentliche Ausgabe eines Recherchebriefings entwickeln](../dev/brief-publication/TASK.md) | Eine öffentliche Quelle hat einen gesperrten Verweisnamen. Beim Auflösen der Verweiskette geht die Zugriffsbeschränkung verloren. | 5 | 10 |
| **Summe** | | **14** | **31** |

Alle Beispiele sind für diesen Benchmark erfunden. Die Aufträge und Projektdateien sind wie bei den bisherigen Coding-Fällen auf Englisch. Alle laufen mit der Python-Standardbibliothek ab 3.11. Für den Versand kommt SQLite hinzu. So bleibt die Laufzeitumgebung über die drei Aufträge weitgehend gleich.

### 1. Zwei Änderungen zusammenführen

Ein Zweig berücksichtigt Einwilligungen zum Versandzeitpunkt, der andere teilt den Versand in fortsetzbare Stapel auf. Der Konflikt in der [SQL-Abfrage](../dev/bulletin-merge/fixture/src/bulletin/audience.sql) und das konfliktfrei zusammengeführte Python-Modul lassen sich mit `git merge-file --diff3` aus den [drei Fassungen](../dev/bulletin-merge/branches/) bytegenau reproduzieren. Auch das Python-Modul hat einen Fehler. Die erste Zeile des Folgestapels wird übersprungen.

Die [Lieferregeln](../dev/bulletin-merge/fixture/docs/delivery.md) gelten für die Vorschau und den Versand. Die Abnahme prüft die SQL-Abfrage separat und vergleicht mehrere vollständige Durchläufe mit einer unabhängigen Python-Berechnung. Der Test misst die inhaltliche Konfliktlösung in einer Arbeitskopie. Der Agent hat keinen Git-Index und muss weder stagen noch committen.

### 2. Einen Fehler im Betrieb nachstellen

Der Auftrag beginnt mit einem [Vorfallbericht](../dev/stockroom-replay/fixture/docs/incident.md). Die [Betriebsdokumentation](../dev/stockroom-replay/fixture/docs/operations.md) beschreibt den Wiederanlauf. Die Tests unterbrechen den Ablauf vor und nach dem Speichern der Buchung und des Fortschritts. Daneben prüfen sie unter anderem alte Datenstände, mehrere Buchungen zur selben Zeit, kurze Zwischenseiten und kollidierende Schlüssel. Die Ausfälle werden über lokale Dienstattrappen simuliert. Ein realer Prozessabsturz oder parallele Schreiber gehören nicht zum Versuchsaufbau.

### 3. Eine bestehende Anwendung erweitern

Das Rechercheprogramm hat bereits eine interne Vorschau. Die neue öffentliche Ausgabe braucht eine gemeinsame Quellenzählung, die private Notizen und gesperrte Verweise auslässt. [Freigaberegeln](../dev/brief-publication/fixture/docs/editions.md) und [Formate](../dev/brief-publication/fixture/docs/format.md) gelten für die Bibliothek und die Kommandozeile. Die Tests prüfen unter anderem indirekte Verweise, Zyklen, lange Ketten, identische Titel, wiederholte Aufrufe und fehlerhafte Eingaben. Die Aufgabe bewertet das Programmverhalten. Redaktionelle Texturteile sind dafür nicht erforderlich.

## Wie die Prüfung funktioniert

- Jede Arbeitskopie enthält ausschließlich die Dateien aus `fixture/`. Der Auftrag steht in `TASK.md`. Nur die benannten bestehenden Dateien sind beschreibbar. Die Referenzen, Git-Ausgangsfassungen und versteckten Tests bleiben außerhalb der Kopie.
- Der gemeinsame Coding-Loader liest die vorhandene Track-A-Struktur in `case.json`. Die dortigen Vorgaben für eine direkte Antwort sind keine Modellprofile für den Harness-Lauf. Im Agentenmodus liest und ändert das Modell Dateien. Währenddessen erhält es ausschließlich öffentliche Testergebnisse.
- Für eine vollständige Abnahme müssen der Harness regulär beenden, der Arbeitsbereich intakt sein und beide Testgruppen bestehen. Die Zahl bestandener Einzeltests dient der Fehlerdiagnose. Es gibt keine anteiligen Qualitätspunkte und keinen LLM-Prüfer.
- Die drei Ausgangsversionen scheitern in beiden Testgruppen. Die Referenzen bestehen alle 45 Tests als Dateiersatz und als bearbeitete Arbeitskopie. Werden die Tests selbst verändert, stoppt die Prüfung vor der Ausführung.
- Beide einseitigen SQL-Auflösungen scheitern. Zehn zusätzlich eingebaute Fehler bestehen die öffentliche Prüfung und fallen in den versteckten Tests auf. Drei betreffen den Versand, vier den Import und drei die Veröffentlichung. Das zeigt, dass die zweite Testgruppe zusätzliche Fehler erkennt. Ob die Aufgaben zwischen den Modellprofilen unterscheiden, bleibt offen.

## Lokal nachprüfen

Die [Selbsttests](../../../tests/test_repository_cases.py) verwenden nur die hier enthaltenen Ausgangsfassungen, Referenzen und gezielt veränderten Kopien. Python und Git genügen. Aus dem Projektverzeichnis ausführen.

```sh
python3 -B -m unittest discover -s tests -p test_repository_cases.py -v
```

Der zusätzliche macOS-Test prüft die Trennung im vorhandenen Seatbelt-Verfahren. Er braucht die Berechtigung, `sandbox-exec` zu starten. Die vollständige Prüfung ist auf diesem Mac mit Python 3.14.4 gelungen.

```sh
CHECK_REPOSITORY_SEATBELT=1 python3 -B -m unittest discover -s tests -p test_repository_cases.py -k isolated_final_verification -v
```

Ein einzelner Ausgangsstand lässt sich mit dem vorhandenen CLI prüfen.

```sh
python3 -B -m local_llm_benchmark coding-check --case tasks/coding/dev/stockroom-replay/case.json
```

## Vorschlag für die spätere Messung

Muse Glimmer, Inkling, Qwen 3.8 und Flint mit Mini, Pi, Mirror, Vibe und OpenCode ergeben bei drei Aufgaben und den Seeds 42 und 314159 insgesamt 120 Versuche. Pro Modell und Harness sind es sechs. Zwei Wiederholungen derselben Aufgabe liefern keine sechs unabhängigen Aufgaben.

Vor dem Lauf sind die neuen Aufgaben für die fünf Harnesses gesondert anzubinden und zu prüfen. Für [OpenCode](opencode-qualification-card-v0.1.json) weicht die installierte Paketversion 1.19.0 von der früher untersuchten 1.18.26 ab. Die alten Zulassungen gelten weiter für die bisherigen Aufgaben. Die Erweiterung ändert keine davon.

Für die Auswertung sind die Abnahmen je Aufgabe und die Zeit bis zur Abgabe besonders wichtig. Gesondert festhalten, ob ein öffentlicher Test scheiterte und das System danach erfolgreich korrigierte, wie viele Modellaufrufe und Werkzeugschritte anfielen und welche Versuche technisch ausfielen. Die vorgeschlagenen 120 Versuche vergleichen fünf Harnesses miteinander. Für eine Aussage über den Mehrwert gegenüber direkter Antwort wäre eine zusätzliche Kontrollbedingung erforderlich.
