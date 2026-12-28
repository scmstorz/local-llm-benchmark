# Was erklärt einen guten Schachzug?

**Schritt 2 · Stockfish und elf Regeln aus BinProp · 23. Dezember 2026**

[QUEEN-Probe](chess-queen-pilot-v0.1.md) · [Vorstudie und Herkunft der Stellungen](../docs/chess-coach-research-20261223.md) · [Literatur](../docs/chess-coach-research-20261223.bib)

## Das Ergebnis in Kürze

Unser Trainer soll einem Anfänger sagen können, was sich durch seinen Zug ändert. Bei sechs bekannten Eröffnungsfragen haben wir dafür zwölf Zugwege und 96 Varianten untersucht. Wir haben elf vorab geprüfte Originalfunktionen aus vier BinProp-Bibliotheken verwendet und die Auswahl mit dem publizierten Algorithmus berechnet. Kein Sprachmodell bekam die Aufgabe, neue Erklärungen zu generieren.

**Nur zwei Vergleiche hatten genug unterschiedliche, plausible Fortsetzungen für unsere vollständige Prüfung.** Bei einem davon bestätigte eine Regel den Materialgewinn. Bei dem anderen trennte keine ausgewählte Regel die Wege stabil. Die übrigen vier lassen sich mit diesem Aufbau nicht belastbar beurteilen. Eine Quote „BinProp löst eine von sechs Aufgaben“ wäre irreführend.

Die hilfreichsten Erklärungen entstanden, als wir auf zwei Brettern dieselbe gegnerische Idee durchspielten. Bei taktischen Fragen war mitunter eine einzige Antwort entscheidend. Im Folgenden sind die Erläuterungen eigene Schlussfolgerungen aus den Brett- und Engine-Prüfungen. Die BinProp-Funktionen liefern Wahrheitswerte.

## Ein Beispiel zum Nachspielen

Die Ausgangsstellung aus dem Trainer entsteht nach `1.e4 c5 2.Nc3 Nc6 3.Nf3 e5 4.Bc4 Be7 5.d3 d6 6.O-O Nf6`. Der Schüler möchte wissen, was **7.a4** bringt. QUEEN nannte Raumgewinn. Unsere erste eigene Erklärung betonte, dass Weiß auf …b5 mit axb5 reagieren kann.

Das war zu knapp. Spielt Schwarz sofort …b5, kann Weiß auch nach 7.h3 den Bauern schlagen. Der Läufer c4 und der Springer c3 erreichen beide b5. Stockfish schlägt in dieser Variante 8.Bxb5 vor. „Ohne a4 droht sofort …b5“ wäre als Begründung zu stark.

### Was passiert, wenn Schwarz …b5 vorbereitet?

Die folgende Gegenprobe haben wir **nach** den ersten Messungen ergänzt. Schwarz deckt b5 mit …a6. Weiß spielt in beiden Varianten denselben legalen Zug Re1. Die Verwendung von Re1 macht den Unterschied sichtbar. Weiß ist keineswegs zu diesem Zug verpflichtet.

| Gemeinsame Idee von Schwarz | Mit 7.a4 | Mit 7.h3 |
|---|---|---|
| …a6 8.Re1 | +0,23 | +0,05 |
| …b5 greift den Läufer c4 an | +2,20 | +0,06 |
| Was empfiehlt Stockfish jetzt? | 9.axb5 | 9.Bb3 |
| Wenn Weiß stattdessen mit dem Läufer auf b5 schlägt | −3,03 | −3,01 |

Alle Bewertungen in Bauerneinheiten aus weißer Sicht, jeweils eine neue Suche mit 900.000 Knoten ab der erreichten Stellung. Das sind Bewertungen der angegebenen Folgen. Bei freier schwarzer Antwort nach 7.a4 liegt der Vorteil von Weiß nur bei +0,32.

**Warum kann Schwarz den Bauern auf b5 nicht einfach zurücknehmen?** Nach `7.a4 a6 8.Re1 b5 9.axb5 axb5` haben beide a-Bauern ihre Linie verlassen. Jetzt sieht der weiße Turm von a1 den schwarzen auf a8. Auf `10.Rxa8 bxc4 11.dxc4` hat Weiß den Turm erbeutet, den Läufer aber abgegeben. Nach 9.axb5 bevorzugt Stockfish für Schwarz 9…Na5. Der Turmgewinn ist eine mögliche Folge des unvorsichtigen Rückschlags.

> **So könnte der Trainer antworten.** Dein Läufer steht auf c4. Schwarz kann ihn mit dem b-Bauern angreifen und den Vorstoß vorher mit …a6 absichern. Mit a4 kannst du den b-Bauern dann selbst mit einem Bauern schlagen. Nimmt Schwarz mit dem a-Bauern zurück, wird die ganze a-Linie frei. Schau mal, welche schwarze Figur dein Turm jetzt erreichen kann.

Das ist eine von uns formulierte Beispielantwort. Ob ein Schüler damit die Idee später selbst erkennt, bleibt zu prüfen.

## Alle sechs Fragen

Die Werte bezeichnen die beiden weißen Züge in der angegebenen Reihenfolge. Für jeden Zug galt dasselbe Suchbudget. Die Spalte „Linien“ zählt die plausiblen schwarzen Antworten pro Weg vor dem Abzug von Zugumstellungen.

| Fall | Züge | Weißwerte | Linien | Befund nach acht Halbzügen |
|---|---|---:|---:|---|
| A1 · Muzychuk – Lagno | a4 / Nbd2 | +0,23 / +0,24 | 8 / 3 | Zu wenig Gegenproben. „Entwicklung“ war eine Ersatzwahl mit Passung 0,25. Der Springer durfte bereits vor a4 nach a3. |
| A2 · Zhu – Vaishali | a4 / c3 | +0,43 / +0,39 | 8 / 8 | Drei Zugpaare führten auf dieselben Bretter. Danach war die Gegenprobe zu klein. „Bauernschild“ fiel von 0,50 auf 0,00. |
| A3 · Trainer | a4 / h3 | +0,32 / +0,25 | 8 / 8 | Genügend Varianten. Kein Motiv erreichte die Auswahlschwelle. Die obige Zusatzprobe zeigt einen konkreten Plan. |
| R · Rochade | O-O-O / O-O | +0,95 / −0,74 | 2 / 2 | Zu wenig Varianten. „Material“ war eine Ersatzwahl mit Passung 0,00. Die Perspektive von Schwarz und …h5 waren aufschlussreicher. |
| N1 · Nach 5.Nc3 | Be2 / Nxd4 | +0,24 / −4,61 | 5 / 1 | Nur …Bxd1 bestand nach Nxd4 den Filter. Keine zweite Linie für die Gegenprobe. Der Damenverlust ist direkt nachweisbar. |
| N2 · Nach 5.Be2 | Nxd4 / Nc3 | +4,77 / +0,21 | 6 / 5 | Genügend Varianten. „Material“ erreichte in Auswahl und Gegenprobe je 1,00. Warum die Dame sicher bleibt, erklärt die Diagonale. |

### Zwei Pläne können zusammenpassen

Bei A2 liefen drei Paare nach …a6, …a5 oder …Bg4 durch Zugumstellung zusammen. Zum Beispiel erreichen `6.a4 a6 7.c3` und `6.c3 a6 7.a4` dasselbe Brett mit denselben Zugrechten. Eine sinnvolle Antwort kann erklären, weshalb Weiß beide Ideen verbinden kann. Ein erzwungener Sieger würde die Frage verzerren. Bei A1 steht nach 8.a4 ein Vorstoß …b5 sogar noch innerhalb unseres Plausibilitätsfensters. Eine pauschale Regel über alle a4-Stellungen wäre riskant.

### Die Perspektive entscheidet mit

Bei R steht der weiße g-Bauer auf g4. In der Zusatzprobe spielten wir auf beiden Brettern …h5 und gxh5. Die Stellung nach langer Rochade bewertete Stockfish mit +1,66, nach kurzer mit −0,90. Auf c1 steht der weiße König abseits des Flügels, auf dem Schwarz Linien öffnen kann. Die Dame c7 zielt auf h2. Dort würde ein Damenschlag nach kurzer Rochade Schach geben, nach langer nicht. Das sagt noch nichts darüber, ob der Schlag gut ist.

Die Regel zum Bauernschutz blieb in den beiden untersuchten …h5-Stellungen für Weiß falsch. Eine Regel zum einseitigen Damenangriff lieferte aus **schwarzer** Sicht den passenden Unterschied. Nach kurzer Rochade und …h5 griff die schwarze Dame ein Nachbarfeld des weißen Königs an, nach langer nicht. Das war eine vorab vorgesehene Zusatzdiagnose. In die Hauptauswahl gingen nur die weißen Werte ein. Ein beobachteter Angriff allein erklärt den gesamten Bewertungsabstand nicht.

Auch die Qualität der Varianten ist begrenzt. Nach kurzer Rochade war …b6 bei der ersten Einzelprüfung nur 0,12 hinter …h5. Die mit geringerer Rechenzeit weitergespielte Linie stand nach acht Halbzügen bei +1,19 für Weiß, die …h5-Linie bei −0,67. Ein zunächst plausibler Gegenzug garantiert noch kein dauerhaft gutes Gegenspiel.

### Wenn ein einziges Gegenbeispiel genügt

Bei N1 machte von acht untersuchten Antworten allein …Bxd1 den direkten Damenverlust geltend. Die zweitbeste schwarze Antwort lag in der Nachsuche um 9,29 Bauerneinheiten zurück. Ausgerechnet „Raum“ trennte die wenigen Auswahlvarianten perfekt. Eine zweite plausible Antwort nach dem Fehler fehlte. Ein Trainer, der dieses Motiv zum Grund erklärte, würde an der Frage vorbeireden.

Bei N2 stand ein weißer Läufer auf e2. Auf `7.Nxd4 Bxe2 8.Nxe2` bleibt die Dame auf d1 sicher. Nach acht Halbzügen zeigte die Materialregel in allen sechs plausiblen Nxd4-Linien einen weißen Überschuss und in keiner der fünf Nc3-Linien. Davon waren drei beziehungsweise zwei Linien für die Gegenprobe zurückgehalten. Nach zehn Halbzügen erfüllten noch fünf der sechs Gewinnlinien die Regel. Der Messzeitpunkt kann mitten in einen Tausch fallen.

Die schwarze Antwort auf 7.Nxd4 war nicht in jeder Suche dieselbe. MultiPV hatte …Bxe2 vorn, die Nachsuche …e5. Bei je 900.000 Knoten ab den Stellungen nach …e5, …c5 und …Bxe2 ergaben sich +4,94, +4,65 und +4,87 für Weiß. Der Vorteil blieb in allen drei Beispielen groß. Die im QUEEN-Bericht genannte Präferenz für …c5 bezog sich auf die damalige Suche.

Das Linienmotiv erkannte die relative Fesselung an die Dame in der ersten Ausgangsstellung nicht als hinreichenden Linienvorteil. Es vergleicht mehrere Eigenschaften des gesamten Brettes. Das konkrete Nachspielen von Nxd4 mit anschließender Prüfung, ob …Bxd1 legal ist, trennt die beiden Stellungen unmittelbar.

## Wie die Prüfung ablief

1. **Vorab festgelegt.** Gleiche sechs Entwicklungsstellungen und Zuggeschichten wie bei QUEEN. Der erste Weg der Tabelle war die Bezugsgruppe. Bei a4 ging es um den erfragten Zug. Die alternativen Züge stammten aus der Frage oder den bisherigen Empfehlungen. Unter 0,75 Bauerneinheiten Abstand zugunsten des Bezugszuges behandeln wir die Auswahl nur als Beschreibung möglicher Unterschiede.
2. **Stockfish 18.** Ein Thread, 64 MiB Hash, neue Suche je Auftrag. Festgelegter weißer Zug mit 900.000 Knoten. Danach MultiPV mit acht Antworten und insgesamt 1,2 Millionen Knoten, dann 350.000 je Antwort. Die schwarze erste Wahl wechselte bei fünf der zwölf Wege. 64 von 96 Antworten lagen höchstens 0,50 Bauerneinheiten hinter der besten einzeln bewerteten Antwort desselben Weges.
3. **Fortsetzungen.** Alle 96 Wege nach den beiden Startzügen bis zum zehnten Halbzug fortgesetzt, 90.000 Knoten je weiterem Halbzug. Nach acht Halbzügen zusätzliche Bewertung mit 350.000 Knoten. Die gemessene Zeit der Engine-Aufrufe einschließlich der 29 getrennten Zusatzprüfungen betrug rund 235 Sekunden. Alle gespeicherten Varianten wurden mit python-chess 1.11.2 nachgespielt.
4. **Gegenprobe.** Ungerade Ränge der schwarzen Antworten dienten der Auswahl, gerade Ränge der Prüfung. Innerhalb jedes Falls wurden bei Halbzug acht gemeinsame Stellungen von beiden Wegen entfernt, sonstige Wiederholungen nur einmal gezählt. Brett, Zugfarbe, Rochade- und en-passant-Rechte waren maßgeblich. Dadurch entfielen neun der 64 Einträge. Nur A3 und N2 hatten anschließend für jeden Weg in jeder Teilmenge mindestens zwei Stellungen. N1 nach Be2 und N2 nach Nc3 erreichen sogar über die Fallgrenze dieselbe Stellung. Alle acht weitergerechneten Wege waren paarweise identisch. Die 55 verbliebenen Einträge sind keine unabhängigen Testfälle.
5. **BinProp.** Elf zuvor gelesene Originalfunktionen gemeinsam in einer Bibliothek. Die [Auswahlfunktion](https://github.com/oripress/BinProp/blob/72540645b8bea3d06c441fd4aa48cdc67ec3d078/src/binary_properties/inference.py) lief mit einem eigenen lokalen Auswerter für diese Funktionen. Die Ergebnisse bei gespiegeltem Brett und getauschter Farbe stimmten überein. Die Passung ist der kleinere Anteil aus „trifft auf Weg eins zu“ und „bleibt auf Weg zwei aus“. Der [Algorithmus](https://github.com/oripress/BinProp/blob/72540645b8bea3d06c441fd4aa48cdc67ec3d078/docs/method.md) gewichtet sie mit dem Häufigkeitsunterschied aus der ursprünglichen Entdeckung. Bis zu drei Regeln mit mindestens 0,50 Passung kommen weiter. Eine Ersatzwahl unter der Schwelle zählt bei uns nicht.
6. **Eigene Entscheidungskriterien.** Mindestens 0,75 Passung in beiden Teilmengen bei acht Halbzügen, je mindestens 0,50 nach sechs und zehn Halbzügen auf denselben Pfaden. Zusätzlich muss die Regel zur Frage passen. Die ungefilterte Belastungsprobe ergab keinen stabilen Treffer. Bei N2 sank die Materialpassung der Gegenprobe mit den schwächeren Antworten auf 0,50.

**Herkunft der Regeln.** [DeepSeek V4 Pro](https://github.com/oripress/BinProp/blob/72540645b8bea3d06c441fd4aa48cdc67ec3d078/src/binary_properties/motifs/chess/deepseek-v4-pro.json) lieferte die Regeln zu Bauernschild, Druck in der Königszone, Entwicklung, Figuren auf den Grundreihen, vorgerückten Bauern, verbundenen Türmen, Springervorposten und einseitigem Damenangriff. Dazu kamen Linien und Fesselungen aus [Claude Opus 5](https://github.com/oripress/BinProp/blob/72540645b8bea3d06c441fd4aa48cdc67ec3d078/src/binary_properties/motifs/chess/claude-opus-5.json), Bauernraum aus [Kimi K3](https://github.com/oripress/BinProp/blob/72540645b8bea3d06c441fd4aa48cdc67ec3d078/src/binary_properties/motifs/chess/kimi-k3.json) und Material aus [Qwen 3.5](https://github.com/oripress/BinProp/blob/72540645b8bea3d06c441fd4aa48cdc67ec3d078/src/binary_properties/motifs/chess/qwen3.5-397b-a17b.json). Die Modellnamen bezeichnen die Herkunft der Regeln. Keines dieser Modelle wurde gestartet.

**Gültigkeitsbereich.** Die [Originalstudie von Press und Golubev](https://arxiv.org/abs/2610.23166) betrachtet eine andere Stellungsauswahl, erzeugt ruhige Fortsetzungen und prüft zusätzliche, gezielt verschlechterte Linien. Hier wurden elf von 192 Regeln an drei bekannten Familien mit Weiß am Zug untersucht. Die Schwellen, feste Halbzugzahl und Mischung der Bibliotheken gehören zu diesem Pilotversuch. Die Resultate erlauben keine Aussage über die gesamte Methode, die Lernwirkung oder andere Modelle.

## Konsequenz für den nächsten Schritt

Der Harness sollte zuerst den Schülerzug und die konkrete Einwendung prüfen. Bei einem Plan zwei ähnliche Fortsetzungen gegenüberstellen und auch die stärkste Abweichung zeigen. Bei einer Zugumstellung darf die Antwort beide Pläne zusammenführen. Ein Motiv kann den Blick auf einen Unterschied lenken. Erst wenn die Figuren und Züge dazu passen, gehört dieser Unterschied in die Schülerantwort. Für den Leistungsvergleich müssen die sechs bekannten Fälle getrennt von neuen Partien bleiben.
