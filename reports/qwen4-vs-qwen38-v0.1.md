# Qwen 4 DFlash2 oder Qwen 3.8 im Alltag?

**Stand 19. Dezember 2026 · Beide mit xhigh · 86 Vergleichspositionen je Profil**

**Für verlässliche Antworten würde ich bei Qwen 3.8 bleiben.** Das gilt besonders für Wissen, Zusammenfassungen und Code. Qwen 4 reizt als schneller Entwurfshelfer. Bei den 34 direkten Textaufträgen lag der Median seiner Wartezeit bei **46 Sekunden** gegenüber **206 Sekunden**. Es antwortete 33-mal schneller. Ob sich dieser Vorteil nach der Korrektur noch auszahlt, haben wir nicht gemessen.

Bei quellengebundenen Kurzbeiträgen gehen die Qualitätsurteile auseinander. Dort lohnt es sich, die Argumentation von Qwen 4 anzusehen. Für einen ungeprüft veröffentlichten Text reichen die Befunde bei keinem der beiden Profile.

## Wie gut waren die Texte?

Beide Profile lieferten alle 34 Texte. Die Punkte sind Mittelwerte der jeweiligen Rubrik auf einer Skala bis 100. Die letzten drei Spalten zeigen, welchen Text ein Prüfer im direkten Vergleich derselben Aufgabe und Wiederholung bevorzugte. Diese Urteile ändern die Punkte nicht.

| Aufgabe | Je Profil | Punkte 3.8 | Punkte 4 | 3.8 bevorzugt | 4 bevorzugt | Gleichstand |
|---|---:|---:|---:|---:|---:|---:|
| Wissen | 20 | 90,30 | 72,30 | 15 | 4 | 1 |
| Zusammenfassungen | 6 | 93,25 | 64,92 | 5 | 1 | 0 |
| Quellengebundene Kurzbeiträge | 4 | 80,38 | 62,75 | 1 | 3 | 0 |
| Praktische Texte zur Kalibrierung | 4 | 81,25 | 76,25 | 2 | 2 | 0 |
| **Paarurteile insgesamt** | **34** | – | – | **23** | **10** | **1** |

**Wissen.** Die Prüfer fanden mindestens einen wesentlichen Fehler in 11 von 20 Antworten von Qwen 4 und in keiner von Qwen 3.8. Bei der Frage zur Stromversorgung stellte Qwen 4 etwa die sortierte Dauerlinie als entscheidend für den Speicherbedarf dar. Beim Sortieren geht jedoch verloren, ob die Engpässe aufeinanderfolgen oder zwischendurch Zeit zum Laden bleibt. Beide Modelle überschritten je einmal die Wortgrenze. Auch vor dem Punktabzug bleibt der Abstand groß (91,60 gegenüber 73,05).

**Zusammenfassungen.** In drei der sechs Fassungen von Qwen 4 und keiner von Qwen 3.8 fanden die Prüfer wesentliche Fehler. Beide Qwen-4-Fassungen zu *The Agent Company* stellten die Verwertbarkeit der Ergebnistabelle infrage. Die bereitgestellte Quelle trennte Erfolgsquote, Teilwertung, Schritte und Kosten und nannte Einzelwerte auch im Fließtext. Wer sich allein auf die Zusammenfassung verlässt, verliert hier zentrale Ergebnisse.

**Kurzbeiträge.** Qwen 3.8 erhielt in allen vier Fällen die höhere Einzelwertung. Die Rubrik bewertet unter anderem Fakten, Synthese, Verdichtung und LinkedIn-Stil. Im direkten Lesen überzeugte Qwen 4 dreimal stärker. Beim Beitrag zu Softwareagenten benannte es beispielsweise die Prüfbedingungen genauer. In einer Fassung von Qwen 3.8 wurde aus einem Editorvergleich ein allgemeiner Vorrang der Schnittstelle vor einem Modellwechsel abgeleitet. Wesentliche Fehler gab es in zwei von vier Texten bei Qwen 3.8 und in drei von vier bei Qwen 4. Die verschiedenen Urteile und die kleine Stichprobe lassen die Empfehlung hier offen.

**Praktische Texte.** Bei der Entscheidungsvorlage wurde zweimal Qwen 4 bevorzugt, beim Bibliotheksartikel zweimal Qwen 3.8. Mit höchstens begrenzter Schlusskorrektur brauchbar waren drei von vier Fassungen von Qwen 3.8 und zwei von vier von Qwen 4. Diese beiden Aufgaben dienten der Kalibrierung. Die Urteile stammen von Codex. Persönliche Lesepräferenzen sind separat zu prüfen.

## Was funktionierte bei Code und Werkzeugen?

Ein regulärer Abschluss bedeutet, dass der Ablauf sein Ende erreichte. Für die vollständige Abnahme muss die Lösung auch alle für die Aufgabe vorgeschriebenen Prüfungen bestehen. Für Logs und Dokumente sind zwei Prüfungen nötig. Die automatische Prüfung kontrolliert die vorgegebenen Felder und Belege. Die zusätzliche Inhaltsprüfung vergleicht Aussagen im Freitext mit den Originalquellen.

| Aufgaben | Regulär 3.8 | Regulär 4 | Abgenommen 3.8 | Abgenommen 4 | Nur beidseitig regulär, Abnahmen 3.8 / 4 |
|---|---:|---:|---:|---:|---:|
| Coding | 29/30 | 14/30 | 27/30 | 6/30 | 13 und 6 von 14 |
| Loganalyse | 12/12 | 3/12 | 5/12 | 0/12 | 1 und 0 von 3 |
| Dokumententscheidungen | 10/10 | 7/10 | 5/10 | 0/10 | 4 und 0 von 7 |

**Der Abstand beim Coding bleibt auch ohne Abbrüche sichtbar.** Bei sechs direkten Programmieraufträgen kamen beide Modelle jedes Mal ans Ziel. Qwen 3.8 bestand alle sechs Prüfungen, Qwen 4 nur eine. Mit Mini gelangen Qwen 4 beide Wiederholungen für Pagination und für die PHP-Migration. Bei Mirror kam kein Qwen-4-Durchlauf regulär zum Ende. Die Codequalität unter Mirror bleibt daher offen.

| Coding, je sechs Versuche | Regulär 3.8 | Regulär 4 | Abgenommen 3.8 | Abgenommen 4 |
|---|---:|---:|---:|---:|
| Direkt | 6 | 6 | 6 | 1 |
| Mini | 6 | 4 | 5 | 4 |
| Pi | 6 | 2 | 5 | 1 |
| Mirror | 6 | 0 | 6 | 0 |
| Vibe | 5 | 2 | 5 | 0 |

Von den tatsächlich getesteten Codeartefakten bestanden 27 von 29 bei Qwen 3.8 und 8 von 20 bei Qwen 4. Zwei bestandene Qwen-4-Artefakte stammten aus Versuchen, die am Aufgabenlimit endeten. Das betrifft Mini beim Cache und Pi bei der Pagination. Die Zahl der vollständig erledigten Aufgaben bleibt deshalb bei sechs.

**Berichte.** Qwen 4 lieferte bei 22 Positionen sieben maschinenlesbare Berichte. 15 fehlten, einer der sieben enthielt nur eine Abbruchmeldung. Von den sechs fachlich prüfbaren Berichten hielt einer dem Quellenabgleich stand. Keiner bestand alle automatischen Vorgaben. Bei Qwen 3.8 waren 21 Berichte fachlich prüfbar, alle 21 bestanden den Quellenabgleich, zehn bestanden auch die automatischen Vorgaben.

* Beim Checkout beschrieb Qwen 4 den Verkehr als normal. Im Log stieg die Last während der Kampagne von 31 auf 72 Anfragen pro Sekunde.
* Bei der Rollout-Entscheidung mit Pi (Seed 314159) war die Freigabe nur für die Region Nord sachlich tragfähig. Qwen 4 bestand zehn von elf automatischen Prüfungen. Die vorläufige Tabelle war im Konflikt erwähnt, ihr eigener Pflichtbeleg `REL-PRELIMINARY` fehlte jedoch in der Belegliste. Damit lässt sich die Ablehnung hier auf einen einzelnen fehlenden Beleg eingrenzen.

## Wie lange musste man warten?

Jeweils Median in Sekunden für dieselben Positionen, bei denen beide Profile regulär abschlossen. Die Zeit umfasst auch Laden, Werkzeugnutzung und laufende Prüfungen. Pausen und die spätere Inhaltsbewertung sind ausgenommen. Ein schneller Abschluss kann eine falsche Antwort enthalten.

| Aufgabe | Vergleichbar | Ausgeschlossen | Sekunden 3.8 | Sekunden 4 | 4 schneller |
|---|---:|---:|---:|---:|---:|
| Wissen | 20/20 | 0 | 153 | 40 | 20 |
| Zusammenfassungen | 6/6 | 0 | 272 | 79 | 6 |
| Kurzbeiträge | 4/4 | 0 | 368 | 189 | 3 |
| Praktische Texte | 4/4 | 0 | 413 | 118 | 4 |
| Coding | 14/30 | 16 | 272 | 140 | 9 |
| Loganalyse | 3/12 | 9 | 263 | 259 | 2 |
| Dokumententscheidungen | 7/10 | 3 | 110 | 489 | 2 |

Die Abdeckung bei Texten ist vollständig. Bei Werkzeugen schränkt die Auswahl die Aussage stark ein. Allein bei Mini-Coding war Qwen 3.8 in allen vier vergleichbaren Versuchen schneller (Median 140 gegenüber 422 Sekunden). Für Mirror gibt es kein vergleichbares Zeitpaar. Wie lange es bis zu einer **korrekten, einsatzbereiten** Fassung einschließlich eigener Nacharbeit dauert, bleibt offen.

## Abbrüche und Nachholversuch

Qwen 3.8 schloss **85 von 86** Positionen regulär ab, einmal griff das Zeitlimit des gesamten Versuchs. Qwen 4 erreichte **58 von 86** reguläre Abschlüsse. Die übrigen 28 verteilen sich auf 15 Aufgabenlimits, elf Stopps bei Speicherdruck, einen Verbindungsfehler mit Mirror und eine externe Unterbrechung. Die Speicherstopps betreffen den Einsatz auf diesem Rechner. Welchen Anteil andere Anwendungen daran hatten, ist unbekannt.

Die geplante Ergänzung betraf ausschließlich die Nutzerpause q018 (Pi, Pagination, Seed 42). Der vorab festgelegte Ersatz q087 wurde nach 833 Sekunden wegen angezeigter konkurrierender Aktivität gestoppt. Die Antwortqualität ist unbekannt. Die Position zählt einmal zur Abdeckung. Lässt man sie auf beiden Seiten ganz weg, bleiben beim Coding **26 von 29** vollständige Abnahmen für Qwen 3.8 und **6 von 29** für Qwen 4. Alle übrigen Ausfälle bleiben nach den festgelegten Regeln erhalten.

## Reichweite des Vergleichs

Getestet wurden 25 bekannte Aufgaben in 43 Kombinationen aus Aufgabe und Ablauf mit zwei Seeds. Das ergibt je Profil 86 Positionen. Beide nutzten xhigh, Temperatur 1, top_p 0,95, top_k 20, 131.072 Kontexttokens je Anfrage, kein Token-Gesamtlimit und 60 Minuten je Versuch. Mirror hatte zusätzlich 600 Sekunden je Anfrage.

* `qwen3.8:27b-mlx` lief mit Ollama 0.40.17. Die Antworten und Einzelurteile aus dem [archivierten Vergleich](comprehensive-comparison-with-ripple-v0.1.md) blieben unverändert.
* `qwen4:35b-a3b-dflash2-nvfp4` lief mit Ollama 0.40.22 und einer neueren Mini-Version, die gelieferte Denktexte in Folgeanfragen weitergibt. Die Unterschiede können von Modellvariante, Laufzeitumgebung, Systemlast und Ablauf abhängen. Ein isolierter Effekt von DFlash2 lässt sich daraus nicht ableiten.
* Vier Codex-Prüfer teilten die Arbeit auf. Sie bewerteten 34 neue Texte mit verdeckten Kennungen. Nach Sicherung der Einzelurteile übernahm je Aufgabe ein anderer Prüfer die Paarvergleiche. Quellenurteile wurden separat gesichert. Die Projektgeschichte war teilweise bekannt. Die Prüfung ist deshalb nur teilweise verblindet. Unterschiedliche Bewertungszeitpunkte können die Einzelpunkte beeinflussen.
* Zwei Wiederholungen je Bedingung zeigen Schwankungen. Sie reichen für eine verlässliche Schätzung der Fehlerwahrscheinlichkeit nicht aus. Es gibt keine Gesamtnote über die sieben Aufgabenfamilien.

[Messplan](../docs/qwen4-suite-v0.1.md) · [Bewertungsregeln](../docs/comprehensive-evaluation-v0.1.md) · [Daten mit Zeiten, Abbruchgründen und beiden Wiederholungen](qwen4-vs-qwen38-v0.1.json)

<details>
<summary>Beide Wiederholungen aller 43 Kombinationen ansehen</summary>

Die Spalten zeigen die einzelnen Ergebnisse beider Profile für Seed 42 und danach für Seed 314159. Bei Texten markiert ⚠ mindestens einen wesentlichen Fehler. Die Präferenz nennt den im Paarvergleich bevorzugten Text.

| Text | 42 · 3.8 | 42 · 4 | Präferenz | 314159 · 3.8 | 314159 · 4 | Präferenz |
|---|---:|---:|---|---:|---:|---|
| Antibiotikaresistenzen | 90 | 75,5 | 3.8 | 97 | 71,5 ⚠ | 3.8 |
| Konfidenzintervalle | 95,5 | 79,5 | 3.8 | 89,5 | 74 ⚠ | 3.8 |
| Konfidenzintervalle im Transfer | 59 | 59 | 3.8 | 95,5 | 80 | 4 |
| Verteilte Zahlungen | 88 | 77,5 | 4 | 89,5 | 80,5 | 4 |
| Zinsen und Inflation | 88 | 69,5 ⚠ | 3.8 | 95,5 | 63 ⚠ | 3.8 |
| Screening und Bayes | 94,5 | 72 ⚠ | 3.8 | 94,5 | 73 ⚠ | 3.8 |
| Datenleck bei der Evaluation | 95 | 82 | 4 | 95 | 76,5 | 3.8 |
| mRNA-Impfstoff | 96 | 72 ⚠ | 3.8 | 99 | 63,5 ⚠ | 3.8 |
| RAG und Belegtreue | 97 | 79,5 | gleich | 97 | 71 ⚠ | 3.8 |
| Stromversorgung | 69 | 61,5 ⚠ | 3.8 | 81,5 | 65 ⚠ | 3.8 |
| METR | 90,5 | 61 ⚠ | 3.8 | 95 | 69 | 3.8 |
| MIT Sloan | 93 | 78 | 4 | 97 | 68 | 3.8 |
| The Agent Company | 91 | 50,5 ⚠ | 3.8 | 93 | 63 ⚠ | 3.8 |
| Softwareagenten | 86,5 | 64 ⚠ | 4 | 73 ⚠ | 62 ⚠ | 4 |
| KI und Wertschöpfung | 88,5 | 60,5 ⚠ | 3.8 | 73,5 ⚠ | 64,5 | 4 |
| Entscheidungsvorlage | 85 | 80 | 4 | 61,25 ⚠ | 68,75 | 4 |
| Bibliotheksartikel | 95 | 71,25 | 3.8 | 83,75 | 85 | 3.8 |

Bei Code, Logs und Dokumenten steht „Ja“ für eine vollständige Abnahme und „Nein“ für einen regulären Abschluss ohne Abnahme. Sonst ist der Grund für das vorzeitige Ende angegeben. „Extern“ bezeichnet den Nachholversuch q087.

| Aufgabe | Ablauf | 42 · 3.8 | 42 · 4 | 314159 · 3.8 | 314159 · 4 |
|---|---|---|---|---|---|
| Cache | Direkt | Ja | Ja | Ja | Nein |
| Cache | Mini | Nein | Speicher | Ja | Aufgabenlimit |
| Cache | Mirror | Ja | Speicher | Ja | Speicher |
| Cache | Pi | Ja | Speicher | Nein | Ja |
| Cache | Vibe | Ja | Speicher | Zeitlimit | Speicher |
| Pagination | Direkt | Ja | Nein | Ja | Nein |
| Pagination | Mini | Ja | Ja | Ja | Ja |
| Pagination | Mirror | Ja | Speicher | Ja | Speicher |
| Pagination | Pi | Ja | Extern | Ja | Aufgabenlimit |
| Pagination | Vibe | Ja | Nein | Ja | Aufgabenlimit |
| PHP-Migration | Direkt | Ja | Nein | Ja | Nein |
| PHP-Migration | Mini | Ja | Ja | Ja | Ja |
| PHP-Migration | Mirror | Ja | Speicher | Ja | Verbindung |
| PHP-Migration | Pi | Ja | Nein | Ja | Aufgabenlimit |
| PHP-Migration | Vibe | Ja | Nein | Ja | Aufgabenlimit |
| Checkout | Mini | Nein | Aufgabenlimit | Ja | Aufgabenlimit |
| Checkout | Pi | Nein | Nein | Ja | Nein |
| Uhrabweichung | Mini | Ja | Speicher | Ja | Aufgabenlimit |
| Uhrabweichung | Pi | Nein | Nein | Nein | Aufgabenlimit |
| Warteschlange | Mini | Nein | Aufgabenlimit | Nein | Aufgabenlimit |
| Warteschlange | Pi | Ja | Speicher | Nein | Aufgabenlimit |
| Rollout | Kanonisch | Ja | Nein | Ja | Nein |
| Rollout | Mini | Ja | Nein | Ja | Aufgabenlimit |
| Rollout | Pi | Ja | Nein | Nein | Nein |
| Lieferantenauswahl | Mini | Nein | Nein | Nein | Nein |
| Lieferantenauswahl | Pi | Nein | Aufgabenlimit | Nein | Aufgabenlimit |

</details>
