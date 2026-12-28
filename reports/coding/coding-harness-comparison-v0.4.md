# Fünf Coding-Harnesses im Vergleich

**26. und 27. Dezember 2026 · Version 0.4 · 120 Versuche · 91 vollständige Abnahmen (75,8 %)**

Für diese drei Aufgaben würde ich **Muse Glimmer 1.5 mit OpenCode** als Standard nehmen. Muse bestand mit jedem Harness alle sechs Versuche. Mit OpenCode brauchte es im Median 307 Sekunden. **Inkling 2 Mini mit OpenCode** erreichte ebenfalls 6/6 und war in fünf der sechs direkten Vergleiche schneller. Bei der Veröffentlichung eines Forschungsbriefs brauchte es im ersten Durchlauf allerdings 510 Sekunden, Muse 362. Wer wenig Zeit hat, sollte diese Schwankung kennen.

**Pi hat die meisten Abnahmen.** Der Abstand zu OpenCode beträgt genau einen Versuch. Es ist Flint beim Forschungsbrief mit Seed 42. Hier bestand Pi (c052), OpenCode scheiterte nach abgewiesenen Dateizugriffen (c042). Bei den anderen drei Modellen erzielten Pi, OpenCode und Vibe jeweils **18/18**. Der klarere Unterschied zwischen diesen Harnesses liegt in der Wartezeit.

[Alle 120 Einzelwerte und Aggregate](coding-harness-comparison-v0.4.json) · [Auswertungsskript](../../scripts/coding_harness_report.py) · [Aufgaben und Abnahmeregeln](../../tasks/coding/track-b/repository-cases-v0.1.md) · [Werkzeugrechte](repository-tools-v0.4.md)

## 1. Was hat funktioniert?

Jedes Feld enthält die Zahl der **vollständig bestandenen Versuche von sechs**. Jeder Harness bearbeitete mit demselben Modell drei Aufgaben mit je zwei Seeds. Technische Abbrüche bleiben im Nenner. Die letzte Spalte zählt die Kombinationen aus Aufgabe und Harness, die mit beiden Seeds gelangen.

| Modell | Pi | OpenCode | Vibe | Mini | Mirror | Gesamt | Beide Seeds |
|---|---:|---:|---:|---:|---:|---:|---:|
| Muse Glimmer 1.5 | 6 | 6 | 6 | 6 | 6 | **30/30** | 15/15 |
| Inkling 2 Mini | 6 | 6 | 6 | 6 | 4 | **28/30** | 13/15 |
| Qwen 3.8 | 6 | 6 | 6 | 4 | 4 | **26/30** | 11/15 |
| Flint 1.1 | 3 | 2 | 1 | 0 | 1 | **7/30** | 1/15 |
| **Gesamt** | **21/24** | **20/24** | **19/24** | **16/24** | **15/24** | **91/120** | **40/60** |

Von 60 Kombinationen aus Modell, Harness und Aufgabe gelangen 40 zweimal, 11 einmal und 9 keinmal. Für Flint gelang nur die Veröffentlichung mit Pi in beiden Durchläufen. Zwei Seeds reichen für einen ersten Hinweis auf Wiederholbarkeit.

### Nach Aufgabe

| Aufgabe | Muse | Inkling | Qwen | Flint | Alle | Median bei Erfolg |
|---|---:|---:|---:|---:|---:|---:|
| [Newsletter – SQL-Konflikt und Versandlogik](../../tasks/coding/dev/bulletin-merge/TASK.md) | 10 | 9 | 10 | 2 | 31/40 | 285 s |
| [Lagerbestand – Import nach Abbruch fortsetzen](../../tasks/coding/dev/stockroom-replay/TASK.md) | 10 | 10 | 8 | 1 | 29/40 | 479 s |
| [Forschungsbrief – öffentliche Markdown- und JSON-Ausgabe](../../tasks/coding/dev/brief-publication/TASK.md) | 10 | 9 | 8 | 4 | 31/40 | 521 s |

Die beiden ersten Modelle liegen in jeder Aufgabe höchstens eine Abnahme auseinander. Der Lagerimport lieferte das einzige Beispiel, in dem alle öffentlichen Tests bestanden waren und ein verdeckter Test einen Fehler fand. Qwen mit Mini setzte mehrere Felder mit Doppelpunkten zu einem Buchungsschlüssel zusammen. Enthielt ein Feld selbst einen Doppelpunkt, konnten unterschiedliche Buchungen denselben Schlüssel erhalten. Der Test erwartete für einen Artikel 51 Einheiten und fand 34 (c035, 11/12 verdeckte Tests bestanden).

## 2. Wie lange mussten wir warten?

Die Zeiten messen den überwachten Versuch vom Start des Workers bis zum Ende einschließlich Werkzeugen und Abnahme. Die vorgeschaltete Freigabe, Wartezeiten zwischen Versuchen und menschliche Nacharbeit sind ausgenommen. Zusammen liefen die Versuche **19 h 16 min**, davon **6 h 26 min** für die 29 ohne volle Abnahme. Zwischen erstem Start und letztem Abschluss vergingen rund 21 h 18 min. Kein Versuch erreichte die äußere Grenze von 60 Minuten.

### Mediane der erfolgreichen Versuche in Sekunden

| Modell | Pi | OpenCode | Vibe | Mini | Mirror | Alle Erfolge |
|---|---:|---:|---:|---:|---:|---:|
| Muse | 383 | **307** | 418 | 377 | 398 | 373 |
| Inkling | 327 | **148** | 516 | 225 | 602 | 335 |
| Qwen | 657 | 546 | 999 | 226 | 650 | 657 |
| Flint | 517 | 273 | 720 | – | 1.189 | 517 |

Die Fallzahlen stehen in der ersten Tabelle. Bei Qwen mit Mini fehlen zwei Fehlschläge, bei Flint mit Mirror bleibt nur eine erfolgreiche Messung. Schnelle Abbrüche können den Median über alle Versuche stark drücken. Bei Flint mit Mini beträgt er 92 Sekunden bei **null Abnahmen**.

Bei Inkling lohnt auch ein Blick auf die Gesamtzeit aller sechs Versuche. OpenCode brauchte rund 22 min 15 s und Mini 22 min 50 s. Wegen eines langen OpenCode-Laufs ist der Unterschied in der Summe viel kleiner, als die Mediane vermuten lassen.

### Direktvergleich auf denselben Aufgaben

Verglichen werden gleiche Modelle, Aufgaben und Seeds. Für die Zeit zählen nur Paare, in denen beide bestanden haben. Der Zeitvorteil ist der Median der Differenzen innerhalb dieser Paare. Die beiden Spalten für einseitige Erfolge beziehen sich auf alle 24 Paare.

| OpenCode gegen | Nur OpenCode bestanden | Nur Gegenpart bestanden | Beide bestanden | OpenCode schneller | Zeitvorteil |
|---|---:|---:|---:|---:|---:|
| Pi | 0 | 1 | 20 | **18/20** | 122 s |
| Vibe | 2 | 1 | 18 | **17/18** | 238 s |
| Mini | 4 | 0 | 16 | 10/16 | 49 s |
| Mirror | 6 | 1 | 14 | 13/14 | 185 s |

Auch ohne Flint war OpenCode in 16 von 18 Paaren schneller als Pi, im Median um 111 Sekunden. Gegenüber Pi war es mit Muse und Inkling jeweils fünfmal und mit Qwen sechsmal schneller. **Mini bleibt eine ernsthafte Alternative** für Inkling. Bei Qwen kostet die Wahl von Mini zwei Abnahmen, einmal durch den fehlerhaften Buchungsschlüssel, einmal durch Speicherdruck.

## 3. Wie arbeiten die Harnesses?

Insgesamt sind **3.050 begonnene Modellanfragen** und **3.654 Werkzeugereignisse** belegt. Ein Modellaufruf kann mehrere Werkzeuge anfordern. Für die mittleren vier Spalten nehmen wir nur die 13 identischen Kombinationen aus Modell, Aufgabe und Seed, die **alle fünf Harnesses** bestanden haben. Das sind sechs mit Muse, vier mit Inkling und drei mit Qwen. Diese Auswahl bevorzugt gut lösbare Fälle.

| Harness | Zeit | Modellanfragen | Werkzeugereignisse | Ausgabetokens | Anfragen gesamt, alle 24 | Werkzeuge gesamt, alle 24 |
|---|---:|---:|---:|---:|---:|---:|
| Pi | 303 s | 11 | 18 | 13.580 | 805 | 970 |
| OpenCode | **245 s** | **9** | 16 | **8.996** | 235 | 393 |
| Vibe | 495 s | 17 | 25 | 18.731 | 786 | 952 |
| Mini | 287 s | 16 | **15** | 11.464 | 340 | 315 |
| Mirror | 535 s | 17 | 26 | 17.127 | 884 | 1.024 |

Die mittleren vier Werte sind Mediane pro Versuch. OpenCode kam hier mit weniger Modellanfragen und weniger generierten Tokens aus. Das ist eine plausible Erklärung für den Zeitvorteil. Welchen Anteil Systemprompt, Werkzeugbeschreibungen, Denkaufwand oder Implementierung haben, trennt der Versuch nicht.

**Zählweise.** Modellanfragen sind angelegte native Antwortströme, einschließlich zweier beim Abbruch offener Aufrufe. Ausgabetokens stammen aus den vollständig protokollierten Modellantworten. Werkzeugereignisse sind bei Mini Aktionen mit Beobachtung ohne den Abschlussbefehl, bei Pi zugelassene und blockierte Aufrufe, bei OpenCode gemeldete Werkzeugnutzungen, bei Mirror und Vibe Werkzeugantworten. Auch abgewiesene Aktionen können ein Ereignis auslösen. Eine Shell-Anfrage kann mehrere Operationen enthalten. Die Zähler beschreiben den Ablauf und sind kein einheitliches Maß für produktive Arbeit.

### Haben die Systeme eigene Fehler korrigiert?

Gezählt werden die während der Bearbeitung aufgerufenen öffentlichen Tests, getrennt von der abschließenden unabhängigen Abnahme. Die Auswertung liest das Testergebnis auch dann, wenn der Harness einen fehlgeschlagenen Testbefehl als erfolgreich ausgeführtes Werkzeug meldet.

| Harness | Testläufe | Versuche mit Test | Mindestens ein Fehlschlag | Danach grüner Test | Danach volle Abnahme |
|---|---:|---:|---:|---:|---:|
| Pi | 88 | 24 | 15 | 12 | 12 |
| OpenCode | 28 | 20 | 2 | 2 | 2 |
| Vibe | 53 | 23 | 13 | 9 | 9 |
| Mini | 26 | 20 | 4 | 1 | 1 |
| Mirror | 44 | 20 | 8 | 6 | 4 |
| **Gesamt** | **239** | **107** | **42** | **30** | **28** |

Die Ausgangsversionen sind absichtlich fehlerhaft. Von den 28 später akzeptierten Lösungen mit einem roten Test hatten 25 den Fehlschlag nur vor dem ersten erkennbaren Schreibzugriff. **Drei Fälle** zeigen eindeutig die Folge „Datei geändert → Test gescheitert → erneut geändert → Test bestanden → abgenommen“. Das waren Muse mit Vibe beim Newsletter (c017), Qwen mit Pi beim Forschungsbrief (c054) und Inkling mit Pi beim Newsletter (c076). Diese Unterscheidung verhindert, dass ein Test der Ausgangsfassung als Korrektur eines eigenen Fehlers zählt. Ob der Test die Korrektur ausgelöst hat, bleibt offen.

## 4. Woher kommen die 29 Fehlschläge?

Die Messung verwendet `verified_success` als vorab festgelegtes Kriterium. Dafür müssen sowohl die technische Durchführung als auch die eingereichten Dateien die Prüfung bestehen. **91** Versuche erfüllen beides. **Drei weitere** haben funktionierende Dateien, aber einen technischen Fehler. **23** scheitern in beiden Testgruppen, **einer** nur in den verdeckten Tests. **Zwei** wurden vor der Abnahme gestoppt.

Der Controller protokollierte 105-mal `complete`, zwölfmal `infrastructure_failure` sowie je einmal `safety_stop`, `task_limit` und `tool_loop`. Der Status `complete` bedeutet, dass der Controller einen Endbeleg erstellt hat. 14 dieser 105 Versuche wurden nicht abgenommen. Die folgende Diagnose ordnet jeden Fehlschlag einmal nach seinem auffälligsten Beleg ein. Mehrere Probleme können zusammenwirken.

| Befund | Anzahl | Versuche |
|---|---:|---|
| Konflikt am lokalen Gateway, HTTP 409 | 6 | c004, c071, c074, c079, c106, c111 |
| Unvollständiger GLM-Werkzeugaufruf | 5 | c029, c045, c061, c100, c116 |
| Eingriff bei Wiederholungen | 4 | c013 manuell, c039, c058, c103 automatisch |
| OpenCode-Regelfehler nach abgewiesenen Lesezugriffen | 3 | c042, c077, c093 |
| Wiederholter Werkzeugzyklus im OpenCode-Adapter | 1 | c026 |
| Pi-Sicherung nach 30 öffentlichen Testläufen | 1 | c084 |
| Mirror-Verbindungsende nach rund 600 Sekunden je Anfrage | 2 | c057, c089 |
| Speicherdruck Stufe 2 | 1 | c051 |
| Verdeckter Test scheitert | 1 | c035 |
| Unveränderte Dateien ohne einen der vorigen Befunde | 5 | c007, c023, c036, c068, c087 |

### Drei funktionierende Lösungen bei Mirror

| Versuch | Modell und Aufgabe | Was passierte? |
|---|---|---|
| c057 | Qwen, Forschungsbrief | Zwei Verbindungsfehler nach 600,04 und 600,00 Sekunden. Der zweite trägt einen anderen Fehlertyp. Der strenge Erkenner ordnet den Versuch als Infrastrukturfehler ein. |
| c089 | Qwen, Lagerimport | Abbruch nach 600,10 Sekunden. Die [Regel für Mirrors Anfragelimit](../../local_llm_benchmark/core_comparison_transport.py) greift. Der Versuch zählt als Aufgabenlimit. |
| c111 | Inkling, Forschungsbrief | Anfrage 23 erhielt HTTP 409. Mirror arbeitete weiter und beendete den Prozess mit Exitcode 0. Die Anbindung verlangt für die volle Abnahme einen fehlerfreien Transport über alle Anfragen. |

Alle drei bestanden die öffentlichen und verdeckten Tests. Für die Frage „Welche Dateien konnte ich verwenden?“ ergibt das Mirror **18/24** statt **15/24** vollständiger Erfolge. Qwen kommt bei der reinen Dateiprüfung auf 28/30, Inkling auf 29/30. Die ursprüngliche Wertung bleibt bestehen.

### Ein eigenes Problem bei sehr schnellen Folgeanfragen

Bei vier Mirror- und zwei Vibe-Versuchen meldete unser [Gateway](../../local_llm_benchmark/core_profile_gateway.py) insgesamt **17-mal HTTP 409**. In allen 17 Fällen lag der Beginn der nächsten Anfrage im äußeren Protokoll nur **3,0 bis 17,1 Millisekunden** vor dem Ende der vorherigen, erfolgreich abgeschlossenen Anfrage. Das Gateway übermittelt das Ende des Antwortstroms und speichert danach sein Journal, bevor es die Sperre freigibt. Jeder neue Aufruf bei belegter Sperre wird sofort abgelehnt.

Das passt zu einer zeitlichen Überschneidung zwischen einer schnellen Folgeanfrage und dem Abschluss der Protokollierung. Die Zeitstempel erfassen nicht direkt den Moment der Sperrfreigabe. Der genaue Ablauf muss in einem kontrollierten Test nachgestellt werden. **Nur bei c111 ist eine funktionierende Lösung trotz dieses Fehlers belegt.** Bei c004, c071 und c079 erreichte Mirror seine Fehlergrenze. Bei c074 und c106 beendete Vibe den Prozess mit einem Fehler. Ob alle fünf ohne die 409-Antworten bestanden hätten, wissen wir nicht.

## 5. Flint im Detail

**Flint hat vor allem Schwierigkeiten, überhaupt eine Änderung in die Arbeitskopie zu bringen.** Von 30 Versuchen endeten sieben mit einer abgenommenen Lösung. Bei 21 weiteren fand die Abschlussprüfung keine geänderte Datei. In c106 änderte sich eine Datei, die Tests scheiterten. Für c013 fehlt die abschließende Prüfung. Die anderen drei Modelle hinterließen bei jeder durchgeführten Dateiprüfung mindestens eine Änderung.

Von allen 3.050 Modellanfragen entfielen 1.460 auf Flint, darunter 1.259 auf gescheiterte Versuche. Der Median aller Flint-Versuche lag bei 32,5 Anfragen und 41,5 Werkzeugereignissen. Bei Muse waren es 13,5 und 20. **Elf Infrastrukturfehler** bei Flint lassen sich genauer aufteilen.

- **Fünf Parserfehler mit Mini.** Mini verlangte eine JSON-Aktion nach Schema und übergab keine Liste nativer Tools. Trotzdem meldete die Anbindung fünfmal einen unvollständigen GLM-Werkzeugaufruf. Im sechsten Versuch c013 enthielt eine einzige Antwort bereits 16.862 Anforderungen von `run_public_tests`. Tatsächlich lief bis zum manuellen Stopp nur ein öffentlicher Test. Hier muss man die konkrete Kombination aus Modellpaket, Ollama-Parser und Mini-Protokoll untersuchen. Ohne Ausgabe vor dem Parser lässt sich die Ursache keiner einzelnen Schicht sicher zuweisen.
- **Drei Regelfehler mit OpenCode.** Flint verwendete einen erfundenen Präfix `/workspace/`. In der letzten Runde von c042, c077 und c093 wurden jeweils vier, vier und drei verschiedene Leseziele abgelehnt. Unser [Adapter](../../local_llm_benchmark/opencode_tools.py) ersetzte die Argumente jedes gesperrten Aufrufs durch `{}`. Damit sah OpenCode mehrere identische, ungültige Aufrufe. Es meldete einen Regelfehler mit Verweis auf `doom_loop`. Danach protokollierte der Transport einen Verbindungsabbruch. Die Pfade waren unzulässig. Dass die einzelnen Anfragen für die Schleifenerkennung gleich aussahen, hat unsere Anbindung mitverursacht. In c026 erkannte dagegen unser eigener Wächter vier identische Werkzeugrunden.
- **Drei Eingriffe bei Wiederholungen.** Bei c013, c039 und c058 folgte die technische Fehlermeldung dem Eingriff. Ein weiterer automatischer Eingriff bei c103 steht im Wächterprotokoll, obwohl der Controller `complete` meldet. Der Abbruch ist kein Beweis für einen eigenständigen Defekt des Rechners.

### Was bei den Werkzeugaufrufen verborgen bleibt

Bei Vibe ersetzt die [Zugriffskontrolle](../../local_llm_benchmark/repository_tools.py) einen abgewiesenen Aufruf durch eine ungefährliche Fehlermeldung über das Bash-Werkzeug. Für die nächste Modellanfrage wird der ursprüngliche Auftrag wiederhergestellt. Wer nur das native Vibe-Protokoll zählt, kann deshalb fälschlich schließen, Flint habe nie schreiben wollen.

In den jeweils letzten wiederhergestellten Anfrageverläufen der sechs Flint/Vibe-Versuche stehen 93 Änderungsanforderungen. **87 davon wurden abgewiesen.** 66 der abgewiesenen Aufrufe enthielten denselben Pfad doppelt unter `path` und `file_path`. Die Regel erlaubt nur einen eindeutigen Pfadparameter. Bei c007 waren alle 20 Änderungsversuche gesperrt. In c090 blieben nach 18 Ablehnungen vier durchgelassene Änderungsaufrufe und schließlich eine bestandene Lösung. Diese Zahlen beschreiben den sichtbaren Verlauf, einschließlich möglicher Versuche an Hilfsdateien.

Auch mit Pi, wo alle 24 Versuche den Controllerstatus `complete` erreichten, bestand Flint nur 3/6. In c036 und c068 registrierte Pi 85 und 150 Bash-Ereignisse ohne einzigen nativen Schreibaufruf, in c084 liefen 30 öffentliche Tests bei unverändertem Code. Die drei übrigen Modelle bestanden mit Pi 18/18. Selbst wenn man Flints elf Infrastrukturfehler versuchsweise ausklammert, bleiben **7/19**. Unter den 18 als `complete` gekennzeichneten Versuchen sind es **7/18**. Beides sind ausgewählte Teilmengen. Der Befund spricht für ein echtes Problem in der Werkzeugnutzung mit den untersuchten Profilen. Wie gut Flint eine reine Programmieraufgabe ohne diese Schnittstellen lösen würde, bleibt offen.

## 6. Konsequenzen

1. **Für die tägliche Arbeit** würde ich Muse mit OpenCode wählen und Inkling mit OpenCode als schnelle Alternative verwenden. Wer bereits mit Pi arbeitet, hat bei den drei stärkeren Modellen hier keinen Qualitätsnachteil gesehen. Für Git-Konflikte gibt es erst einen Aufgabentyp. Eine Rangfolge der drei stärkeren Modelle lässt sich daraus kaum ableiten.
2. **Vor der nächsten Messung** würde ich den 409-Fall offline mit unmittelbar aufeinanderfolgenden Anfragen reproduzieren. Der Test muss auch zeigen, dass echte Parallelaufrufe weiterhin abgewehrt werden. Bei OpenCode sollten verschiedene gesperrte Pfade für die Fehlerbehandlung unterscheidbar bleiben. Die Zugriffsgrenzen bleiben erhalten. Für Vibe sollten Tests gleiche, widersprüchliche und fehlende Pfadparameter getrennt abdecken.
3. **Für Flint** zuerst eine kurze Probe mit dem Mini-Schema und dem GLM-Parser durchführen. Danach unter einer neuen Versionsnummer nur die betroffenen Kombinationen plus unveränderte Kontrollen erneut messen. Solche Diagnoseversuche separat berichten. Für eine neue Gesamtrangliste unter geänderten Werkzeugregeln wäre wieder eine gemeinsame Messung nötig.
4. **Für bessere Unterscheidbarkeit** weitere eigenständige Aufgaben aufnehmen. Ein guter Kandidat ist eine Änderung, bei der die erste naheliegende Lösung alle bekannten Tests besteht, aber ein reales Randproblem offen lässt. So ließe sich untersuchen, ob das System selbst wirksame Zusatztests entwirft. In dieser Runde trennte nur ein verdeckter Test eine öffentlich grüne von einer vollständig bestandenen Lösung.

## Messbedingungen und Nachprüfung

Gemessen wurde ausschließlich v0.4 mit dem festgeschriebenen Commit `e639844`, Ollama 0.40.25, Mini aus diesem Stand, Pi 0.84.4, Mirror 0.1.0, Vibe 2.26.1 und OpenCode 1.19.0. Es gab zwei Durchläufe mit Seeds 42 und 314159, rotierende Reihenfolge, 60 Minuten pro vollständigem Versuch, kein Token-Gesamtlimit und keine Wiederholung gestarteter Versuche. Muse und Qwen nutzten xhigh, Inkling max, Flint aktiviertes Thinking. Der Kontext je Anfrage betrug 131.072 Tokens, bei Flint 262.144. Die [JSON-Datei](coding-harness-comparison-v0.4.json) enthält Modellkennungen, Paketprüfsummen und Samplingwerte. Vorproben und ältere Teilläufe sind ausgeschlossen.

Drei Aufgaben bleiben drei Aufgaben. Wiederholungen, Profile und Harnesses erhöhen die Zahl gemessener Abläufe. Sie belegen weder eine allgemeine Überlegenheit noch den Mehrwert gegenüber direkter Antwort. Die Tests messen das vereinbarte Verhalten der Dateien. Wartbarkeit, Stil, tatsächlicher Reviewaufwand und unbeobachtete Fehler sind offen. Die Eingriffe wurden während des Laufs ausgebaut und erfolgten daher nicht für alle Versuche nach identischem Verfahren. Das betrifft insbesondere Laufzeiten bei Schleifen. Der Wächter protokollierte zehn automatische Fortsetzungen, drei Eingriffe und den Abschluss. Hinzu kommt der manuelle Stopp bei c013.

Zur Reproduktion auf dem Messrechner aus dem Projektverzeichnis ausführen. Die erste Zeile vergleicht den neu berechneten Export mit dem gespeicherten Bericht. Die privaten Rohdaten bleiben im Ergebnisverzeichnis. Die Tests für den veröffentlichten Datensatz funktionieren auch ohne diese Rohdaten.

```sh
python3 -B scripts/coding_harness_report.py | cmp - reports/coding/coding-harness-comparison-v0.4.json
python3 -B -m unittest tests.test_coding_harness_report
```

Der [Auswerter](../../scripts/coding_harness_report.py) prüft den Plan, die Vollständigkeit aller Kombinationen, die Zuordnung der Einzelbelege, die Bereinigung und die Testresultate. Das Feld `finding` ist die nachträgliche Diagnose. Die ursprünglichen Felder `status` und `accepted` bleiben davon unabhängig. Die lokalen Belege liegen unter `results/agentic-studies/opencode-comparison-v0.4/cells/<ID>/`. Die Rohprotokolle enthalten lokale Pfade und werden nicht mit dem Bericht ausgegeben.
