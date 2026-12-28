# Kann QUEEN erklären, warum ein Zug gut ist?

**23. Dezember 2026 · Sechs Entwicklungsstellungen · [Messwerte und Fragen](chess-queen-pilot-v0.1.json) · [Vorstudie mit Stellungsquellen](../docs/chess-coach-research-20261223.md)**

QUEEN 4B fand in der freien Analyse viermal dieselbe erste Wahl wie Stockfish 18. Die zwei anderen Empfehlungen lagen in der Kontrollsuche nur 0,07 und 0,13 Bauerneinheiten zurück. Doch selbst eine fehlerfreie Zugfolge konnte mit einer falschen Erklärung einhergehen. Für den Chess Opening Coach würde ich QUEEN vorerst als möglichen Lieferanten von Varianten behandeln. Eine ungeprüfte Übernahme als Antwort für Anfänger würde ich bei keiner der sechs gezielten Fragen empfehlen.

## Ein einziger anderer Zug im fünften Zugpaar

Wir spielen zweimal dieselbe Eröffnung. In der ersten Fassung entwickelt Weiß im fünften Zug den Springer nach c3, in der zweiten den Läufer nach e2. Sonst bleibt der Ablauf gleich.

`1.e4 g6 2.d4 Bg7 3.Nf3 d6 4.c4 Bg4 5.Nc3 (oder 5.Be2) Nc6 6.d5 Nd4`

Beide Male ist Weiß am Zug. Darf der Springer von f3 den schwarzen Springer auf d4 schlagen?

- **Nach 5.Nc3 kostet das die Dame.** Der Springer f3 steht zwischen dem schwarzen Läufer g4 und der weißen Dame d1. Nach 7.Nxd4 ist der Weg über f3 und e2 frei. Schwarz spielt 7…Bxd1. QUEEN erkennt die Fesselung. Die gezielte Antwort untersucht dann Be2, Be3 und h3. Sie zeigt dem Fragenden den drohenden Damenverlust nach seinem Zug nicht.
- **Nach 5.Be2 kann Weiß zugreifen.** Jetzt versperrt der weiße Läufer auf e2 den Weg zur Dame. Ein anschauliches Beispiel ist 7.Nxd4 Bxe2 8.Nxe2. Die Läufer sind getauscht und Weiß hat einen Springer gewonnen. Das ist eine mögliche Fortsetzung. Stockfish bevorzugt bei der vorgegebenen Zugwahl die Antwort 7…c5.

**Was mich an der freien Analyse überrascht hat.** Für die zweite Stellung gibt QUEEN genau die lehrreiche Folge 7.Nxd4 Bxe2 8.Nxe2 aus. Im selben Text steht, der Läufer g4 fessele den Springer f3 an die Dame. Der weiße Läufer auf e2 schließt diese direkte Fesselung aus. Ein Test, der Zugwahl und Legalität prüft, würde diesen Fehler übersehen.

Auf die gezielte Frage empfiehlt QUEEN ebenfalls 7.Nxd4, sieht den Materialvorteil und nennt das legale 7…Bd7. Es erklärt dabei die Rolle von e2 nicht. In einer Nebenvariante lässt es einen König von e2 nach g1 ziehen. Die Variante steht außerhalb der formal geprüften Hauptlinie.

## Alle sechs Stellungen

Die ersten beiden Spalten mit QUEEN-Zügen zeigen jeweils die ausdrückliche **Empfehlung**. Ein Modell darf auf die Frage nach einem Zug eine bessere Alternative empfehlen. Es soll trotzdem die Frage beantworten. Englische Notation mit N für Springer und B für Läufer.

| Frage | QUEEN frei | QUEEN gezielt | Stockfish frei | Meine Prüfung der gezielten Antwort |
|---|---|---|---|---|
| A1 · Muzychuk – Lagno, 8.a4 | Nbd2 | Nbd2 | Nbd2 | a4 kommt als Alternative vor. Sein Zweck bleibt offen. In einer anderen Linie soll …b5 einen Springer auf f3 vertreiben. Der Bauer greift a4 und c4 an. |
| A2 · Zhu – Vaishali, 6.a4 | c3 | a4 | c3 | Raum und Kontrolle über b5 passen. Die zusätzliche Begründung, a4 sichere b3 für einen Springer, ist irreführend. Gerade der Schutz des Bauern a2 für b3 entfällt. |
| A3 · Coach, 7.a4 | h3 | a4 | a4 | Raumgewinn passt. Dass …b5 den Läufer auf c4 angreifen würde und a4 die Antwort axb5 vorbereitet, fehlt. Nach dem angegebenen Re1 stehen Läufer c1 und Dame d1 weiterhin zwischen den angeblich verbundenen Türmen. |
| R · 11. Rochade | O-O-O | O-O-O | O-O-O | Vergleicht beide Flügel und empfiehlt die lange Rochade. Schreibt Weiß einen Mehrbauern zu, obwohl beide Seiten sieben haben. Das Risiko von …h5 nach kurzer Rochade bleibt offen. |
| N1 · Nxd4 nach 5.Nc3 | Be2 | Be2 | Be3 | Erkennt die Fesselung. Die Antwort …Bxd1 auf den erfragten Zug fehlt. |
| N2 · Nxd4 nach 5.Be2 | Nxd4 | Nxd4 | Nxd4 | Erkennt den Gewinn, überspringt die Bedeutung des Läufers e2. Die freie Analyse enthält den oben beschriebenen Widerspruch. |

Bei **a4** fiel mir besonders die dritte Stellung auf. In der freien Analyse versteht QUEEN …a6 als Vorbereitung für …b5. Ausgerechnet bei der Rückfrage nach a4 bleibt es beim allgemeinen Raumgewinn. Auf die tatsächlichen Fortsetzungen der beiden Meisterpartien hatte QUEEN keinen Zugriff über die Eingabe. Ob es Partien aus dem Training kannte, ist unbekannt. Die spätere Partieführung ist eine Illustration, eine andere plausible Erklärung wäre ebenfalls zulässig.

Bei der **Rochade** kommt es darauf an, *wo* sich Linien öffnen können. Der weiße g-Bauer ist bis g4 vorgerückt. Nach 11.O-O kann Schwarz ihn mit …h5 angreifen. Die Dame c7 zielt schon auf h2. Nach 11.O-O-O steht der König auf c1 abseits dieses Angriffs. Das ist ein belegbarer Unterschied. Die Engine-Werte allein beweisen diesen Zusammenhang nicht.

## Gegenprüfung und Grenzen

| Geprüfter Aspekt | Befund |
|---|---|
| Technischer Abschluss | 12 von 12 regulär beendet, alle mit ausdrücklich ausgegebenem legalem Zug |
| Strukturierte Felder | 12 von 12 Hauptvarianten beginnen mit der Empfehlung und sind vollständig legal. 103 Halbzüge und 36 Kandidateneinträge geprüft. Freitext und Nebenvarianten sind darin nicht enthalten. |
| Übereinstimmung mit Stockfishs freier erster Wahl | 4 von 6 frei und 4 von 6 gezielt. Bei A2 und A3 wechselte die Empfehlung zur erfragten Option. |
| Feste Zugvorgabe, Bewertung in Bauerneinheiten aus weißer Sicht | R lang +0,95 und kurz −0,74. N1 Nxd4 −4,61 und Be2 +0,24. N2 Nxd4 +4,77. |
| Zeit je Antwort im Median | 11,8 Sekunden Generierung, 18,2 Sekunden einschließlich neuem Prozess und Laden. Ohne Stockfish und Bewertung. |

**Versuchsaufbau.** Je Stellung einmal die englische Standardfrage nach dem besten Zug und einmal eine eigenständige englische Anfängerfrage zum konkreten Zug. Die zweite Frage bekam keine erste Antwort mitgeliefert. Gleiche Zuggeschichte pro Paar bis zur Entscheidung, keine Bewertungen, Namen, künftigen Züge oder Werkzeuge. Die zuerst gestellte Frage wechselte von Paar zu Paar. Die abgeleiteten Seeds stimmen pro Paar und auch zwischen den beiden Springerstellungen überein. Je Bedingung nur ein Versuch.

**Technik.** [QUEEN PAWN-8](https://huggingface.co/princeton-nlp/queen_pawn-8/tree/5027687fac08b64b2403b13aca5b198e68294fe9) mit dem [Mac-Port von fmhall](https://github.com/fmhall/queen/blob/8bbc889c210f07e91d48563a0fea89446101cad9/docs/mac-inference.md) auf einem M4 Max mit 64 GiB. Brettencoder über MPS, Decoder über MLX mit BF16. [Originalprofil](https://huggingface.co/princeton-nlp/queen_pawn-8/blob/5027687fac08b64b2403b13aca5b198e68294fe9/inference_config.json) mit Temperatur 0,6, top_p 0,95, top_k 20, bis zu 2.048 Ausgabetokens und Basis-Seed 20260823. Die Prüfsummen, die Brettanbindung und der numerische Vergleich des Ports in FP32 auf zwei Kontrollstellungen bestanden. Das garantiert keine identischen Stichproben auf CUDA.

**Kontrolle.** python-chess 1.11.2 prüfte die formal ausgegebenen Züge und ausgewählte Aussagen am Brett. Stockfish 18 mit einem Thread und 64 MiB Hash suchte pro Stellung frei mit 1,5 Millionen Knoten und pro fest vorgegebenem Zug mit je 900.000 Knoten. Die Vorabkontrollen blieben bei der Nachprüfung mit den zusätzlichen Modellzügen identisch. Für die Abstände wurden beide Züge mit demselben festen Budget verglichen. Kleine Differenzen können sich umkehren. In A2 etwa gewann c3 die freie Suche, mit Zugvorgabe lag a4 um 0,04 vorne.

**Einordnung.** Direkte Übernahme verlangte vorab eine Antwort auf die Frage, einen tragfähigen Zusammenhang am Brett und keine wesentliche Falschaussage. Das Übernahmeurteil ist eine offene Einzelfallprüfung durch Codex. Es gibt keine zweite unabhängige Bewertung und keine Lernmessung. Die sechs bekannten Stellungen gehören zu nur drei Familien, immer mit Weiß am Zug. Daraus folgen weder eine allgemeine Fehlerquote noch eine Spielstärke oder Aussagen über andere Modelle. Der Versuch prüft auch keine deutschen Ausgaben.

**Nächste Probe.** Der Harness sollte zuerst den Schülerzug selbst durchspielen und die stärkste konkrete Einwendung suchen. Bei strategischen Alternativen anschließend mehrere Fortsetzungen mit geprüften [BinProp-Regeln](https://github.com/oripress/BinProp/blob/72540645b8bea3d06c441fd4aa48cdc67ec3d078/docs/method.md) vergleichen. Eine Regel, die beide Wege gleich bewertet, erklärt die Entscheidung kaum. Erst danach lohnt sich der Vergleich mit dem bestehenden Coach und später an bisher unbenutzten Stellungen.
