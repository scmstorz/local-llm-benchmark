# Wie sich die Wahl zwischen Muse und Qwen 3.8 bei denselben zwölf Zusammenfassungen ändert

**21. Dezember 2026 · [Einzelwerte und Stimmen](summary-review-v0.1.json) · [Ausgangspunkt](muse-glimmer-1.5-vs-qwen-v0.1.md)**

**Bei einer gemeinsamen Neubewertung gewinnt Muse Glimmer 1.5 fünf der sechs Vergleiche nach Punkten und alle sechs bei der direkten Auswahl.** Vorher lag Qwen 3.8 nach Punkten in allen sechs Paaren vorn. Die Texte sind bytegleich geblieben. Geändert hat sich, wann und unter welchen Bedingungen sie bewertet wurden.

Für diese drei Quellen würde ich zuerst Muse ausprobieren. Für eine allgemeine Empfehlung zu neuen Dokumenten fehlt vor allem die Rückmeldung, welche Fassungen dem Leser am wenigsten Nacharbeit bereiten.

## Der Vergleich

Je zwei vorhandene Fassungen pro Modell und Thema. Die Endziffern 1 und 2 stehen für die Seeds 42 und 314159. Jede Zeile stellt zwei Antworten auf denselben Auftrag mit demselben Seed gegenüber. A zeigt den Median dreier unabhängiger Einzelbewertungen je Text auf der bisherigen Skala von 0 bis 100. B und C zählen die Stimmen für Muse unter jeweils sechs Paarentscheidungen.

| Paar | Bisher Muse / Qwen | A · Neu Muse / Qwen | B · Frei | C · Mit Rubrik |
|---|---:|---:|---:|---:|
| MIT Sloan 1 | 84 / 93 | **84** / 77,5 | 6/6 | 6/6 |
| MIT Sloan 2 | 89 / 97 | 89 / **91** | 6/6 | 6/6 |
| METR 1 | 84,5 / 90,5 | **84,5** / 71,5 | 6/6 | 6/6 |
| METR 2 | 92,5 / 95 | **87,5** / 78,5 | 6/6 | 6/6 |
| The Agent Company 1 | 82,5 / 91 | **81,5** / 78,5 | 6/6 | 6/6 |
| The Agent Company 2 | 79 / 93 | **80** / 68 | 6/6 | 6/6 |
| **Mittel der sechs Werte je Profil bzw. Stimmen** | **85,25 / 93,25** | **84,42 / 77,50** | **36/36** | **36/36** |

In der letzten Zeile sind die neuen Punkte das Mittel der sechs Textmediane. Über alle 18 neuen Einzelurteile je Profil wären es 84,47 und 77,17. In 16 der 18 Vergleiche innerhalb derselben Bewertungsrunde lag Muse vorn. Der frühere Paarvergleich ergab fünf Stimmen für Muse und einen Gleichstand.

## Woher kommt der Wechsel?

**Die früheren Qwen-Punkte sind der auffälligste Unterschied.** Für jeden einzelnen Qwen-Text lag die historische Bewertung oberhalb aller drei neuen Werte. Bei Muse lag die frühere Punktzahl in fünf von sechs Fällen innerhalb der neuen Spanne. Zwischen den drei neuen Bewertungen pro Text lagen im Median 3,25 Punkte, mindestens 0,5 und höchstens 6. Bei den fünf neu für Muse entschiedenen Paaren überlappten sich die beiden Punktspannen überhaupt nicht.

Den größten Beitrag lieferte die sachliche Richtigkeit. Qwen erhielt früher im Mittel 24 von 25 Punkten, jetzt 16. Bei Muse änderte sich dieser Wert von 20,83 auf 20,28. Diese Dimensionsmittel berücksichtigen alle Einzelurteile. Für Qwen sanken auch die Punkte für Abdeckung und Präzision. In den neuen Einzelurteilen gab es bei zwei Qwen-Fassungen insgesamt vier Meldungen wesentlicher Fehler und bei Muse keine. Die Zahlen sind Urteile von Codex. Sie zeigen, wie empfindlich ein Vergleich auf die Bewertung reagiert. Welche Prüfung jede strittige Aussage sachlich am besten einordnet, muss am Ausgangstext geprüft werden.

**Die Reihenfolge erklärt die neue Wahl bei diesen Texten nicht.** Muse gewann 36-mal an erster und 36-mal an zweiter Stelle. Die Entscheidung änderte sich bei keiner der 36 Vertauschungen. Gleichstände waren möglich. Eine erneute Zuordnung direkt über die Textinhalte der Prüfpakete bestätigte alle 72 Entscheidungen unabhängig von der Ergebnistabelle. Ein allgemeiner Positionseffekt in anderen Aufgaben bleibt möglich.

**Die Rubrik veränderte die Einstufung der Fehler.** In B enthielten 27 von 36 Paarurteilen mindestens einen ausdrücklich als wesentlich eingestuften Einwand zu Qwen. In C waren es acht. Bei Muse waren es eins bzw. null. Die Wahl fiel trotzdem in beiden Verfahren immer auf Muse. Beide Prüfergruppen sahen Auftrag und Quelle. C erhielt zusätzlich die vollständige Karte einschließlich inhaltlicher Erwartungen, Fehlerregeln und Gewichten. Welcher Bestandteil den Unterschied ausmachte, lässt sich daraus nicht bestimmen.

## Zwei Stellen, an denen man den Unterschied sehen kann

### MIT Sloan 1 · Ein früher übersehener Einwand

Die Quelle beschreibt wachsende direkte Emissionen bei vergleichsweise kleinem Anteil (K01, P04). Muse formulierte „wachsend, aber begrenzt“. Bei Qwen stand „Zudem sinken Emissionen“, gefolgt von Gründen für geringere Emissionen. Das lässt sich als absoluter Rückgang lesen. Denkbar wäre auch eine Verringerung gegenüber einem Szenario ohne Effizienzgewinne. Dieser Vergleich ist im Satz nicht ausdrücklich genannt.

Das frühere Einzelurteil vergab 93 Punkte und enthielt keinen Fehlervermerk. Alle drei neuen Einzelprüfer beanstandeten den Satz als wesentlich. Auch alle zwölf Paarprüfer nannten ihn, elf davon als wesentlich. Damit lässt sich ein Teil des früheren Widerspruchs konkret auf unterschiedliche Befunde zurückführen.

### MIT Sloan 2 · Der eine verbleibende Widerspruch

Qwen schrieb „ein vierfacher Rückgang des Energiebedarfs von KI“, Muse „eine vierfache Senkung der Energieintensität“. Die Modellrechnung in P04 betrifft die Energie pro Leistungseinheit. Wenn die Nutzung zunimmt, kann der gesamte Energiebedarf trotz höherer Effizienz wachsen.

Alle drei Einzelprüfer erkannten die ungenaue Bezugsgröße bei Qwen und stuften sie als leicht ein. Die sechs freien Paarprüfer hielten sie durchweg für wesentlich. Mit Karte bewerteten zwei von sechs sie als wesentlich, vier als leicht. Alle zwölf wählten Muse. Mehrere Paarprüfer hielten den Fehler im zentralen Mechanismus für wichtiger als die zu definitive Formulierung von Muse über das Verfehlen von Klimazielen.

Die Punkte machen die Verrechnung sichtbar. Bei zwei Einzelurteilen je Modell mit den jeweiligen Medianwerten erhielt Muse 25 statt 24 Punkte für Faktenabdeckung. Für die Präzision der Aussagen erhielt Qwen 10 statt 7, bei den übrigen fünf Komponenten gab es Gleichstand. Das ergibt 91 zu 89 für Qwen. Der Vergleich zeigt, wie die Bewertung eines Nebenpunkts und die Abdeckung einer Kernaussage in unterschiedlicher Richtung wirken können. Ob diese Verrechnung dem Nutzungszweck entspricht, ist eine redaktionelle Entscheidung.

## Was wir künftig anders machen sollten

1. Für eine belastbare Aussage über zwei Profile beide im selben Durchgang neu prüfen, mit einigen unveränderten Kontrolltexten aus früheren Runden. Alte Punkte als historische Vergleichswerte behalten.
2. Bei einem Widerspruch zuerst die konkret strittige Aussage, den Quellenabschnitt und die Schwere des Fehlers vergleichen. Gewichte erst diskutieren, wenn die Prüfer über denselben Sachverhalt urteilen.
3. Vor dem Lesen festlegen, welche Verwechslungen im jeweiligen Auftrag die unmittelbare Verwendung ausschließen. [Persönliche Wahl und Änderungsaufwand](../docs/text-use-review-v0.1.md) getrennt erheben. Bei der zweiten Klimafassung wäre eine Frage besonders aufschlussreich. Würde der Leser einen ansonsten bevorzugten Text nach der Korrektur von „Energiebedarf“ weiterhin nehmen?

## Aussagegrenzen und Verfahren

Grundlage waren die drei bekannten englischen Quelltexte mit ihren deutschen Zusammenfassungen. Vorab festgelegt waren 36 neue Einzelurteile, dann 72 Paarurteile. Die 36 frischen Codex-Instanzen erhielten jeweils einen Auftrag pro Thema, ohne Modellbezeichnung, alten Punktestand oder Laufzeit. Alle liefen mit demselben geerbten Modell und der Einstellung high. Die Einzelurteile wurden vor den Paarurteilen gesichert. Je Thema und Wiederholung wurden in B und C beide Anordnungen je dreimal geprüft. Ab vier Stimmen galt ein Paar als entschieden. C verlangte eine Gesamtentscheidung unter ausdrücklicher Kenntnis der Regeln, keine zweite Punkteberechnung. Die Eingaben wurden maskiert, der Auswerter kannte die frühere Messung. Die Dateisysteme waren gemeinsam zugänglich.

Die Auswahl der Fälle erfolgte wegen eines auffälligen früheren Ergebnisses. Die 72 Entscheidungen beziehen sich auf **sechs Paare aus drei Quellen**. Ähnliche Fehler eines Prüfermodells können sich wiederholen. Die alten und neuen Prüfungen unterscheiden sich auch in Zeitpunkt und Zusammenstellung. Weder ein Modellwechsel des Prüfers noch eine bestimmte Ursache der veränderten Strenge lässt sich isoliert nachweisen. Der Versuch belegt weder eine persönliche Präferenz noch einen generellen Vorteil von Muse bei beliebigen Zusammenfassungen. Keine der ursprünglichen Noten wurde ersetzt.
