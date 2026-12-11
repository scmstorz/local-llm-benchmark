# Sechs-Modelle-Vergleich: Laufplan und Bewertung eingefroren

30. November 2026. **Vorbereitung fertig; der große Lauf ist nicht gestartet.**

Der Eigentümer hat bestätigt, Lightning/Vibe unverändert teilnehmen zu lassen.
Der fehlgeschlagene exakte Probeabschluss bleibt als solcher erhalten; die
belegte Werkzeugfähigkeit ist eine getrennte technische Zulassung. Das ist
keine Ausnahme von späteren Aufgabenverträgen und kein behauptetes 15/15.
Die ursprünglichen strikten Zulassungsgates bleiben unverändert. Ein eigener
Plan-Compiler prüft die Rohbelege und die gesonderte Eigentümerentscheidung.

## Vollständige Matrix

| Modell | Übernommene Rohversuche | Neue Versuche | Gesamt |
|---|---:|---:|---:|
| Qwen 3.8 xhigh | 40 | 46 | 86 |
| Gemma 4 Thinking | 0 | 86 | 86 |
| Inkling 2 Mini max | 39 | 47 | 86 |
| Nemotron Bolt Thinking | 38 | 48 | 86 |
| Nemotron Lightning Thinking | 0 | 86 | 86 |
| Ornith 1.5 Thinking | 0 | 86 | 86 |
| **Gesamt** | **117** | **399** | **516** |

Jedes Modell erhält dieselben 25 bekannten Aufgaben, 43 jeweils passende
Aufgaben-/Ablauf-Kombinationen und zwei Wiederholungen. Die zusätzlichen zwei
praktischen Textfälle bleiben Kalibrierungsmaterial, kein neuer Holdout.
Die 117 übernommenen Rohversuche enthalten fünf echte Fehlversuche. Sechs
historische äußere Unterbrechungen bleiben separat erhalten; ihre sechs
ausdrücklich geplanten neuen Versuche sind in den 399 enthalten.

Erste Runde: **141** fehlende Positionen mit Seed 42. Zweite Runde: **258**
Positionen mit Seed 314159. Begonnene Versuche werden nicht automatisch
wiederholt; spätere Fortsetzungen nehmen ausschließlich ungestartete auf.

Gemeinsame Grenzen: 131.072 Kontext pro Anfrage, tatsächlich verbleibender
Kontext für Denken und Antwort, kein Token-Gesamtlimit, 60 Minuten je ganzem
Versuch. Die addierte aktive Sicherheitsgrenze beträgt 399 Stunden, keine
Laufzeitprognose. Gates, Cleanup und Pausen liegen separat. Mirror behält sein
natives 600-Sekunden-Limit je Anfrage. Die Anfrage-/Schritt-Notgrenzen sind
Schutzgrenzen, keine Vorhersage des tatsächlichen Verbrauchs.

## Gemeinsames Bewertungsverfahren

Die [eingefrorene Methodik](../docs/comprehensive-evaluation-v0.1.md) gilt für
neue und übernommene Rohantworten. Alte Qualitätsurteile bleiben unverändert und
werden nicht als neue Punkte importiert.

* Bestehende fallbezogene Rubriken und harte Anforderungen gelten für alle
  Modelle. Quellenbindung, Lesbarkeit, Formaterfüllung, Transport,
  Zuverlässigkeit und Laufzeit werden getrennt ausgewiesen.
* Für praktische Texte bleibt die vorhandene 35/15/20/20/10-Rubrik erhalten.
  Die vier bekannten Lesbarkeitsmerkmale werden ungewichtet daneben beurteilt;
  gelieferte Fassung und Redaktionsgrundlage bleiben getrennte Fragen.
* Für Logs und Dokumententscheidungen ergänzt die vorhandene Quellenprüfung
  der wesentlichen Freitextbehauptungen die automatischen Vertragsprüfungen.
  Für Coding bleiben Artefakterfolg und strikter Transport getrennt.
* Zunächst werden Einzelurteile eingefroren; erst danach folgen sekundäre
  Textpaare innerhalb derselben Aufgabe, desselben Ablaufs und derselben
  Wiederholung. Höchstens 204 Textantworten, 132 Quellenprüfungen und 510
  Textpaare sind vorgesehen; dazu kommen 180 Coding-Positionen. Fehlende
  Antworten und echte Fehler bleiben sichtbar.
* Codex bewertet nach diesen Regeln. Der Nutzer muss nicht alle Texte selbst
  beurteilen; freiwillige persönliche Stichproben bleiben separate Belege.
  Keine zusätzlichen kostenpflichtigen Judge-Aufrufe, keine universelle
  Gesamtnote, keine behauptete unabhängige vollständige Blindheit.

Zwei Seeds liefern deskriptive Wiederholungsbelege. Historische und neue Epochen
sowie die prospektiv geänderte Status-Überwachung werden kenntlich gemacht;
kein vollständig frisch randomisierter Zeitvergleich wird behauptet.

## Geprüfte Bindungen und Pausen

562 Lauf-Abhängigkeiten und 331 Bewertungs-Abhängigkeiten wurden nach dem
Einfrieren geprüft. Die 15 technischen Befunde, 595 technischen Artefaktbindungen
und die alten 11.642 Artefaktprüfsummen mit 494+7 Quellbindungen sind erhalten.
Die Metadatenprüfung bestätigt Ollama 0.40.17, alle sechs Modellartefakte,
Hardware/OS und unveränderte installierte Harness-Identitäten. Zum erfassten
Vorbereitungszeitpunkt waren Backend und bekannte Ressourcenblocker leer.
Unmittelbar vor einem späteren Start ist eine neue Ressourcenprüfung nötig.

Der additive Executor behandelt Pausen auch vor Modellzulassung: noch nicht
gestartete reine Ressourcenprüfungen bleiben als solche erhalten. Ein gestarteter
Worker wird nicht auf diesen Weg zurückgesetzt. SIGINT/SIGTERM lösen den
Cleanup-Pfad aus; ein weiterer Stop unterbricht diesen nicht erneut. Entladen
wird nur das noch zu bereinigende, gebundene eigene Modell. Alte eingefrorene
Controller und Messartefakte bleiben unverändert.

14 neue Kriterien-/Plan-/Pausentests und 14 Publikations-Policy-Tests bestanden.
Zusätzlich wurden die vollständigen realen Plan- und Protokollbindungen geprüft.
Die Startvorlage ist absichtlich nicht autorisiert und wird vom Laufcontroller
abgewiesen. In dieser Vorbereitungsphase gab es keine Generierung, Modellladung,
Entladung oder Verbraucheränderung.

Plan-SHA256:
`aad42e6124f86ec4130cbb28d842d43605a4a9ce0f2312f694732060a8d4c37b`

Bewertungs-SHA256:
`4991bfb912a975ea9399f8bd9066d738830a17c8ce43a2131a3495c2bffaee61`

Der konkrete private `PLAN.md` enthält Matrix, Grenzen und Prüfsummen. Eine
anschließende Ausführungsentscheidung wird an beide Prüfsummen und die sechs
genannten neuen Ersatzversuche gebunden. Die vorliegende Zustimmung zur
Einordnung des Probe-Ausgabefehlers ist keine solche Startentscheidung.
