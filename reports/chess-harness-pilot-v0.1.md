# Welchen Unterschied kann der Schüler am Brett sehen?

**Schritt 3 · Eigenständiger Schach-Harness · 23. Dezember 2026**

[Aufgaben und Ausführung](../tasks/chess/v0.1/README.md) · [QUEEN](chess-queen-pilot-v0.1.md) · [Stockfish und BinProp](chess-binprop-pilot-v0.1.md)

## Was der Versuch zeigt

Bei allen sechs bekannten Beispielen erzeugte der Prototyp eine deutsche Erklärung mit einer Rückfrage und nachspielbaren Varianten. Das ist zunächst ein Funktionstest. Die Regeln wurden anhand dieser sechs Fälle entworfen. Gerade bei der Rochade und beim Verlust der Dame war der vorhandene Coach bereits stark. Am interessantesten finde ich die ergänzenden Gegenbeispiele und die Möglichkeit, den Grund einer Antwort am Brett zu überprüfen.

Der Prototyp benötigt für diese Aufgaben kein Sprachmodell. Er kennt aus den Eingabefeldern Stellung, Zug und Vergleichszug. Er führt beide aus und prüft je nach Brettbild konkrete Einwände. Ein geprüfter Zusammenhang bestimmt die Erklärung. Die Formulierungen stammen aus deutschen Satzbausteinen. Die Frage selbst wird angezeigt. Eine beliebige Frage aus einem Gespräch kann diese Version noch nicht interpretieren.

## Besonders aufschlussreich war das Springerpaar

Gleiche Eröffnung, einmal mit 5.Nc3 und einmal mit 5.Be2. Die Eingabe fragt beide Male nach dem Schlag auf d4. In der ersten Stellung antwortet der Prototyp so.

> Spiel lieber Be2. Nach Nxd4 kann der Läufer von g4 mit Bxd1 deine Dame auf d1 schlagen.
>
> Dein Springer auf f3 versperrt ihm den Weg. Mit dem Schlag auf d4 räumst du die Diagonale.

Der vorhandene Coach nennt den Verlust im ersten Satz ebenfalls korrekt. In seinen vertieften Hinweisen folgt allerdings die Formulierung „Nach Nxd4 bleiben angegriffen: keine eigenen Steine“. Darauf folgt der Damenverlust. Falls mit „bleiben“ nur vorher schon angegriffene Steine gemeint sind, fehlt dem Leser diese Einschränkung. Als Übersicht über die neue Stellung ist der Satz irreführend. Das ist ein Befund zu diesem einzelnen Durchlauf.

In der zweiten Stellung ergibt die Prüfung einen anderen Rat.

> Spiel Nxd4. Dein Läufer auf e2 steht zwischen dem gegnerischen Läufer auf g4 und deiner Dame auf d1.
>
> Auf Bxe2 schlägt dein Springer mit Nxe2 zurück. Damit sind die Läufer getauscht und du hast einen Springer gewonnen. Nach Nc3 könnte der gegnerische Springer selbst mit Nxe2 zuschlagen.

Der Coach bevorzugt ebenfalls Nxd4 und nennt den Einfluss des Läufers e2 auf g4. In seiner Antwort fehlt der ausdrückliche Zusammenhang mit der sicheren Dame. Genau an dieser Stelle hatte QUEEN trotz richtiger Variante fälschlich eine Fesselung an die Dame behauptet. Der neue Harness sucht auf der Linie zwischen Angreifer und Dame nach einer weiteren Figur und spielt den möglichen Abtausch nach. …Bxe2 ist eine Illustration. Schwarz kann anders antworten.

## Gegenüberstellung

| Fall | Bestehender Coach im Regelbetrieb | Eigenständiger Prototyp | Meine Einordnung |
|---|---|---|---|
| A1 · a4 oder Nbd2 | Nennt …b5 und liefert aus der Suche den Plan h3, Na3, Nc4. | Zeigt die beiden Wege des Springers nach c4 und den möglichen Angriff von b5. Prüft, dass Na3 vorher schon legal war. | Der Coach liefert hier mehr konkrete Zugfolge. Die Pfeile des Prototyps zeigen einen denkbaren Weg, keine Garantie für dessen taktische Güte. |
| A2 · a4 oder c3 | Erklärt …b5 und findet c3 in zwei von drei untersuchten Fortsetzungen. | Spielt beide Reihenfolgen mit …a6 nach und vergleicht Belegung und Zugrechte. | Die gleiche Stellung ist ein nachprüfbarer Grund, beide Pläne zu verbinden. Für andere Antworten bleibt die Reihenfolge offen. |
| A3 · a4 oder h3 | Beschreibt die Kontrolle von b5 und mehrere mögliche Folgezüge. Ein Teil der Erklärung vergleicht mit Re1. | Hält …a6, Re1 und …b5 auf beiden Brettern konstant. Führt den Bauernrückschlag bis zum Turm auf a8 vor und zeigt die Abweichung …Na5. | Hier ergänzt die Gegenprobe eine anschauliche Begründung. Der Turmgewinn setzt einen Fehler voraus. |
| R · beide Rochaden | Erklärt …h5, g4, den Unterschied zwischen g1 und c1 sowie die Dame c7. Nennt auch h4 als Plan. | Zeigt dieselbe schwarze Idee und den König neben oder fern von h2. | Der Kern ist bei beiden gut. Der Coach gibt den weiterführenden Plan, der Prototyp die kürzere Gegenüberstellung. |
| N1 · Nxd4 nach 5.Nc3 | Erkennt die Fesselung an die Dame. Die ausführliche Angriffsliste kann verwirren. | Prüft …Bxd1 und die Alternative Be2. | Die knappe Antwort genügt. Be2 ist die bessere der beiden erfragten Möglichkeiten. |
| N2 · Nxd4 nach 5.Be2 | Erkennt den richtigen Zug und den Läufer e2, erklärt die Blockade zur Dame nicht ausdrücklich. | Zeigt, wo der Läufer gestoppt wird und wie Weiß zurückschlägt. | Der Grund für den geänderten Rat ist hier besonders gut sichtbar. |

Meine offene Durchsicht ergab in den sechs kurzen Prototypantworten keinen wesentlichen Brettfehler. Das ist ein Urteil desselben Codex, der die Regeln entworfen hat. Die automatische Prüfung testet Legalität und ausgewählte Beziehungen. Sie beweist weder, dass alle sprachlichen Aussagen stimmen, noch, dass die Antworten beim Lernen helfen.

## Welchen Zusatz bringt BinProp?

Wir haben mit demselben Erklärer und denselben gespeicherten Suchergebnissen je eine Fassung mit und ohne das in Schritt 2 bestätigte Materialmotiv erstellt. Nur N2 erhielt den Zusatz.

> Nach vier Zügen pro Seite hatte Weiß in allen 6 geprüften Folgen mit Nxd4 mehr Material. Mit Nc3 war das in keiner der 5 Vergleichsfolgen so.

Alle elf Linien wurden nochmals bis zum Messpunkt nachgespielt und das Material nachgezählt. Bei den übrigen fünf Antworten blieb der Wortlaut identisch. Das war angesichts des einzigen vorab zugelassenen Motivs zu erwarten. Der Zusatz bestätigt den Vorteil in mehreren Beispielen. Die entscheidende Erklärung mit dem Läufer e2 steht bereits im Grundtext. In der Ansicht bleibt der Zusatz aufklappbar. Es wurde keine neue Suche über alle BinProp-Motive durchgeführt.

## Technische Bilanz

| Fall | Stockfish für die beiden erfragten Züge in Bauerneinheiten | Varianten im Prototyp | Prototyp in s | Coach in s |
|---|---|---:|---:|---:|
| A1 | +0,23 / +0,24 | 4 | 2,23 | 15,14 |
| A2 | +0,43 / +0,39 | 4 | 3,20 | 15,01 |
| A3 | +0,32 / +0,25 | 9 | 4,39 | 14,51 |
| R | +0,95 / −0,74 | 4 | 3,52 | 15,01 |
| N1 · Nxd4 / Be2 | −4,61 / +0,24 | 3 | 1,70 | 15,01 |
| N2 · Nxd4 / Nc3 | +4,77 / +0,21 | 5 | 2,90 | 15,01 |
| **Median** | | | **3,05** | **15,01** |

Die Spalte mit den Weißwerten stammt aus der Suche des Prototyps. Für N1 steht der erfragte Schlag zuerst. Die Reihenfolge in Schritt 2 war umgekehrt. Zeiten sind je ein beobachteter Aufruf, ohne Programmstart und Erzeugung der Brettansicht. Die unterschiedlichen Budgets lassen keine allgemeine Aussage über die Geschwindigkeit der Verfahren zu.

- **Referenz.** [Chess Opening Coach](https://github.com/scmstorz/chess-opening-coach/blob/22b564037e6ab0e7945c6e3570cc7ccfb109aa3c/backend/chess_coach/service.py) mit seiner tiefen Analyse, vier Kandidaten, fünf Sekunden pro Suchauftrag und eigener SQLite-Datenbank im Arbeitsspeicher. Lokale Eröffnungsdaten, kein privates Buchwissen und kein Ollama. Geprüft wurde die Regelantwort des vorhandenen Systems. Der vollständige persönliche Coach mit Modell und Büchern kann anders antworten.
- **Prototyp.** Stockfish 18 mit einem Thread, 64 MiB Hash, je 900.000 Knoten pro erfragtem Zug und 350.000 pro Zusatzsuche. Bei unter 0,75 Bauerneinheiten Abstand wird kein eindeutiger Sieger ausgerufen. Der Hinweisteil nutzt ausschließlich die eingefrorene Motivstudie. Deren Hauptsuche benötigte rund 202 Sekunden, getrennt vom damaligen explorativen Nachtrag. Im jetzigen Lauf dauerte die Wiederprüfung des N2-Zusatzes unter 0,01 Sekunden.
- **Kontrollen.** 25 Suchvarianten und 29 angezeigte Beispiele nachgespielt. Alle sechs Fälle mit vertauschten Farben und gespiegelten Brettern wiederholt. Derselbe Erklärungsweg griff jeweils erneut. Bei A2 und A3 wechselte die Reihenfolge der fast gleich bewerteten Züge. Das änderte die vorsichtige Einordnung nicht. Spiegelungen sind keine neuen Testpartien.
- **Entwicklung.** Nach einer ersten technischen Runde wurden Formulierungen, die N2-Alternative und die Überprüfung der stärkeren Abweichung bei A3 ergänzt. Die Tabelle zeigt den anschließenden vollständigen Durchlauf. Die Referenz blieb eingefroren. Es gab keine Auswahl der besten einzelnen Antwort aus mehreren Läufen.

## Vor der nächsten Etappe

Die spannende Frage lautet, wie oft der Harness außerhalb der drei bekannten Familien eine nützliche Erklärung findet und wann er sich besser enthält. Vor der ersten unabhängigen Prüfung sollten wir seine Regeln einfrieren. Im Test zählen eine richtige Erklärung, eine ehrliche Wissensgrenze und eine selbstbewusste Falschaussage getrennt. Als kurze Lernprobe bietet sich an, nach einer veränderten Stellung nur den entscheidenden Gegenzug zeigen zu lassen. Die bisherigen Verständnisfragen sind noch keine solche unabhängige Messung.
