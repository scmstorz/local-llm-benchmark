# Aus einer Partiestellung eine Lektion machen

**Schritt 4 · 23. Dezember 2026 · Technische und didaktische Probe**

Kann ein Trainer aus zwei vorgeschlagenen Zügen eine Frage entwickeln, an der der Lernende den Unterschied selbst entdeckt? Nach den [sechs Entwicklungsstellungen](chess-harness-pilot-v0.1.md) haben wir zwölf neue Stellungen untersucht. Wichtig war die Rückmeldung zur ersten Lernfassung. Die Führung durch die Ideen gefiel dem Lernenden. Ein Teil der Aufgaben war ihm zu leicht.

**Der bisherige Erklärer hat in keiner der zwölf Stellungen einen geprüften Grund geliefert.** Er berechnete für jeden Kandidaten eine Variante und gab seine Wissensgrenze an. Mit weiteren Suchläufen und redaktioneller Arbeit von Codex entstanden zwölf spielbare Lektionen. Der Versuch zeigt, wie viel Arbeit zwischen einer Variante und einer Unterrichtsfrage liegt. Ob die Lektionen dem Lernenden tatsächlich helfen, ist noch offen.

Wer selbst spielen möchte, sollte die folgenden Beispiele erst danach lesen.

## Was automatisch gelang

| Beobachtung | Befund |
|---|---:|
| Neue Stellungen mit zwei legalen Kandidaten und beiden Suchläufen | 12/12 |
| Vom eingefrorenen Harness erkannter Erklärungsfall | 0/12 |
| Beide Suchen favorisieren denselben Zug mit mindestens 0,75 Bauerneinheiten Abstand | 3/12 |
| Beide Abstände unter 0,75 Bauerneinheiten | 9/12 |
| Gesuchter Übungszug schon in der ursprünglichen Hauptvariante | 14/24 |
| Weitere Übungszüge in den Kontrollsuchen | 8/24 |
| Bewusst angebotene Fehlversuche, deren Folgen eigens nachgerechnet wurden | 2/24 |

Die 24 Übungszüge gehören zu zwölf Paaren. Jeder Kandidat bekommt einen eigenen Lernweg. In 21 Fällen wird direkt die gegnerische Antwort gesucht. In drei Fällen zeigt der Trainer diese Antwort schon und lässt den Lernenden den nächsten eigenen Zug finden. Deshalb sind „erste Antwort“ und „Übungszug“ verschiedene Messgrößen. Von den 24 ersten Antworten standen 15 in der ursprünglichen Hauptvariante.

**Die 14 Treffer sind kein unabhängiger Test der Zugvorhersage.** Codex hat die Fragen mit Kenntnis der Suchergebnisse entwickelt. Ein Treffer belegt, dass das Material schon vorlag. Die Engine hat weder die Frage ausgewählt noch bewiesen, dass eine bestimmte Idee den Bewertungsabstand verursacht.

## Drei Beobachtungen aus dem Unterricht

### Eine richtige Variante ist noch keine Erklärung

In einer freien Trainingsstellung räumt ein scheinbar natürlicher Bauernschlag eine Diagonale zur eigenen Dame. Der ursprüngliche Harness zeigte den Damenverlust in seiner Zugfolge und meldete trotzdem, ihm fehle eine geprüfte Erklärung. Seine bestehende Regel setzt einen Springer als wegziehende Figur voraus. Hier war es ein Bauer.

Die Lektion lässt den Spieler nach dem Schlag die Seite wechseln. Erst wenn er Hilfe möchte, lenkt ein Hinweis den Blick auf das geräumte Feld. Die relevante Prüffrage für einen künftigen Erklärer ist, welcher gegnerische Zugriff durch den eigenen Zug neu möglich wird. Dafür braucht er das Brett vor dem Zug, das Brett danach und eine Gegenprobe nach dem anderen Kandidaten.

### Zwei verschiedene Züge können dieselbe Stellung ergeben

Bei Giri gegen Abdusattorov führen `24.Kf2 Tbc8 25.c5` und `24.c5 Tbc8 25.Kf2` zur gleichen Figurenstellung mit identischem Zugrecht, Rochade- und en-passant-Recht. Die Zugzähler sind verschieden. Die Bewertung nach der Zugumstellung beweist keine Gleichwertigkeit gegen jede andere Antwort.

Giri spielte tatsächlich **24.Lf2**. Nach der Offenlegung haben wir den dritten Zug gesondert berechnet. Bei 900.000 Knoten erhielt er +0,34, bei 2,7 Millionen +0,28 aus weißer Sicht. Die beiden vorab gewählten Alternativen erhielten +0,32 und +0,42 bzw. +0,37 und +0,32. Ein Trainer mit zwei fest vorgegebenen Antwortmöglichkeiten hätte eine gleichwertige Idee des Schülers übergehen können.

### Eine falsche Antwort kann die beste Prüfidee sein

Bei Keymer gegen Warmerdam spielte Schwarz 58…f5+. Die Lektion untersucht auch den verlockenden Vorstoß 58…b2. Weiß kann dann auf h8 umwandeln. Nur der Springer gibt sofort Schach. Nach 59.h8=D kann Schwarz 59…f5+ einschieben. Auf 60.Kf3 folgt 60…Lxh8. Der Bauer f6 hat dafür die Läuferdiagonale freigegeben.

Die Lektion prüft diese Fehlidee ausdrücklich. Ein Trainer, der immer nur die stärkste Fortsetzung zeigt, würde den Unterschied zwischen Dame und Springer leicht übergehen. Die Umwandlung gehört zur analysierten Alternative. Sie kam in der Partie an dieser Stelle nicht vor.

## Der Vergleich mit den Partien

Die neun Turnierstellungen stammen aus neun verschiedenen Partien der [Tata Steel Masters 2025, The Week in Chess](https://theweekinchess.com/chessnews/events/87th-tata-steel-2025) ([PGN](https://theweekinchess.com/assets/files/pgn/tatamast25.pgn)). Die tatsächliche Fortsetzung wurde erst nach Festschreiben der Lerntexte ausgewertet. Für die drei persönlichen Trainingsstellungen war der erste legale Versuch schon bei der Auswahl bekannt. Diese Fälle sind aus dem folgenden Vergleich ausgeschlossen.

| Nr. | Partie, Runde und Brett | Kandidaten | Gespielt | Wie viele Halbzüge stimmen ab dem Kandidaten überein? |
|---|---|---|---|---:|
| 02 | Mendonca – Van Foreest, 8.7 | c5 / h6 | 9…c5 | 2 |
| 05 | Caruana – Van Foreest, 2.2 | Dxc3 / bxc4 | 22.Dxc3 | 1 |
| 06 | Mendonca – Erigaisi, 5.1 | cxd4 / Lxd4 | 21…Lxd4 | 3 |
| 07 | Giri – Abdusattorov, 7.4 | Kf2 / c5 | 24.Lf2 | 0 |
| 08 | Keymer – Giri, 6.2 | e4 / Kf7 | 30…Kf7 | 4 |
| 09 | Fedoseev – Harikrishna, 9.6 | Dxb4 / Lxh5 | 23.Lxh5 | 2 |
| 10 | Keymer – Van Foreest, 4.6 | Sd3 / b5 | 55.Sd3 | 1 |
| 11 | Sarana – Mendonca, 13.7 | f5 / Kg6 | 41…Kg6 | 4 |
| 12 | Keymer – Warmerdam, 2.3 | f5+ / b2 | 58…f5+ | 2 |

In acht von neun Partien wurde einer der beiden Kandidaten gespielt. In sechs von neun stimmte auch die erste Antwort überein. Das prüft, wie nah diese ausgewählten Beispiele am Partieverlauf liegen. Es sagt wenig über die Richtigkeit einer Erklärung und nichts über die Absicht eines Spielers. Die Zahl der weiteren übereinstimmenden Halbzüge ist durch die jeweilige Länge der Demonstration begrenzt.

## Messbedingungen und Grenzen

1. **Auswahl.** Drei Eröffnungsstellungen einschließlich eines Übergangs, sechs Mittelspiele und drei Endspiele. Bewusste Mischung aus taktisch auffälligen und ruhigen Entscheidungen nach einer kurzen Sichtung mit 45.000 Knoten und bis zu drei Varianten. Kein Austausch nach Beginn der Hauptsuche. Unter den zwölf und gegenüber dem Entwicklungssatz waren weder das jeweilige Ausgangsbrett noch das Brett nach den ersten sechs Halbzügen identisch. Ähnliche Ideen können wiederkehren. Die Partiequellen und die Auswahl sind nicht repräsentativ.
2. **Basis.** [Ursprünglicher Harness](../local_llm_benchmark/chess_harness.py), Stockfish 18, ein Thread, 64 MiB Hash, 900.000 Knoten pro Kandidat. Median der Basisanalyse 1,67 Sekunden pro Paar. Die Zeit umfasst weder die Kontrollen noch die didaktische Arbeit. Die bisherigen drei Regelfamilien sind eng gefasst. Aus 0/12 lässt sich keine allgemeine Aussage über Schachmodelle ableiten.
3. **Kontrolle.** 2,7 Millionen Knoten je Kandidat in umgekehrter Reihenfolge, dazu 900.000 Knoten ab beiden Folgebrettern. Jede Suche mit neuer Spielkennung. Beide Läufe verwenden dieselbe Engine. Die vorab übernommene Schwelle von 75 Centipawns ist grob. In Stellung 06 betragen die Abstände 67 und 73, in Stellung 07 wechselt sogar die Reihenfolge bei nur 10 bzw. 5. Beides zählt zur gleichen Gruppe. Ein knappes Ergebnis kann zwei gute oder zwei schwache Züge betreffen.
4. **Didaktik.** Codex in derselben Sitzung nutzte die Vorgeschichte, Kandidaten, Engine-Varianten, Brettgeometrie und 66 zusätzliche Stellungsanalysen mit je 350.000 Knoten. Es gab keinen standardisierten zweiten Modellaufruf. Die Zahl der Rückfragen ist der Aufwand dieser Erkundung, kein ermitteltes Minimum. Für die vollständigen 70 Halbzüge nach den Kandidaten stammen 40 aus ursprünglichen Varianten, 14 weitere aus Kontrollvarianten, 13 weitere aus Zusatzsuchen. Drei Züge wurden gezielt vorgegeben und ab ihrer Folgestellung untersucht. In einer Zusatzsuche lieferte die Engine noch Züge nach einem automatischen Remis wegen unzureichenden Materials. Die Prüfung hielt dort an und protokollierte den Rest getrennt.
5. **Prüfung.** Der [neue Generator](../local_llm_benchmark/chess_transfer.py) prüft Züge, Stellungen, Pfeile, Kandidaten und die Zuordnung zu den Suchdaten. Je Stellung wurde zusätzlich ein konkreter Sachverhalt am Brett geprüft. Der Browserdurchlauf testete beide Wahlreihenfolgen, Hinweise, Auflösung, Rückweg und alle Spielfolgen auf zwei Bildschirmbreiten. Es gab keinen unabhängigen Schachlehrer als Gutachter, keine verblindete Prüfung der Texte und noch keine Messung des Lerntransfers. Die Quellpartien sind öffentlich, eine Erinnerung des Modells ist nicht auszuschließen.

## Was der künftige Harness wissen muss

| Frage des Trainers | Benötigte Daten |
|---|---|
| Was hat sich durch deinen Zug geändert? | Stellung vorher und nachher, neu legale Schläge, verlorene Deckungen, geöffnete Linien und Schachgebote |
| Was wäre bei deinem anderen Zug passiert? | Beide Folgebretter, dieselbe Gegenidee in beiden prüfen, mögliche Zugumstellungen erkennen |
| Warum scheitert die naheliegende Antwort? | Auch schwächere, plausible Schülerzüge gezielt nachrechnen, etwa eine Damenumwandlung |
| Was hast du schon verstanden? | Eigener Zug, selbst gefundene Antwort, gewünschte Hilfen und eine spätere neue Stellung zum gleichen Prinzip |

**Empfehlung.** Zuerst eine allgemeine Prüfung für neu geöffnete Linien bauen. Die persönliche Damenverluststellung, Fall 05 und der Mechanismus des Schachs in Fall 12 bieten verschiedene Entwicklungsbeispiele. Danach an frischen Partien prüfen, ob der Trainer den entscheidenden Unterschied selbst erkennt und einen anderen legalen Schülervorschlag sinnvoll untersucht. Alle zwölf hier verwendeten Fälle gehören ab jetzt zum Entwicklungsmaterial.

[Technik und lokale Ausführung](../tasks/chess/v0.2/README.md) · [Vorstudie und Quellen](../docs/chess-coach-research-20261223.md)
