# Muse Glimmer 1.5, Qwen 3.8 und Qwen 4 im Alltag

**21. Dezember 2026 · xhigh · 25 Aufgaben · 86 Versuche je Profil**

**Für praktische Schreibaufträge und kleine, gut testbare Codeänderungen würde ich zuerst Muse nehmen.** Alle vier praktischen Texte waren laut Rubrik mit höchstens kleinen Korrekturen verwendbar. Alle 30 Codeversuche bestanden die Abnahme. Für Wissensfragen und Zusammenfassungen bleibt Qwen 3.8 meine vorsichtige erste Wahl, wenn fachliche Präzision Vorrang hat. Bei der Auswahl eines Entwurfs lohnt sich dort ein Blick auf Muse. Qwen 4 lieferte jeden der 34 Texte schneller als Muse, mit deutlich mehr wesentlichen Fehlern.

Der wichtigste offene Punkt für die Modellwahl ist die Bewertungsmethode. **Qwen 3.8 erhielt bei 25 von 34 Texten mehr Punkte. Beim direkten Lesen bevorzugten die Codex-Prüfer 28-mal Muse.** Das lässt sich an einzelnen Passagen erklären. Wie oft der Auftraggeber dieselbe Wahl träfe, bleibt offen.

## Texte

Alle drei Profile lieferten alle 34 Antworten. Die Punkte sind Mittelwerte der jeweiligen Rubrik bis 100. In den letzten beiden Spalten stehen der Reihe nach die Anzahl der Entscheidungen für Muse, für das jeweilige Qwen-Profil und der Gleichstände. Jedes Paar gehört zur selben Aufgabe und Wiederholung.

| Aufgabe | Je Profil | Muse | Qwen 3.8 | Qwen 4 | Muse / 3.8 / gleich | Muse / 4 / gleich |
|---|---:|---:|---:|---:|---:|---:|
| Wissen | 20 | 86,43 | 90,30 | 72,30 | 15 / 3 / 2 | 18 / 2 / 0 |
| Zusammenfassungen | 6 | 85,25 | 93,25 | 64,92 | 5 / 0 / 1 | 6 / 0 / 0 |
| LinkedIn-Beiträge | 4 | 76,88 | 80,38 | 62,75 | 4 / 0 / 0 | 4 / 0 / 0 |
| Praktische Texte zur Kalibrierung | 4 | 88,75 | 81,25 | 76,25 | 4 / 0 / 0 | 4 / 0 / 0 |
| **Paarurteile** | **34** | – | – | – | **28 / 3 / 3** | **32 / 2 / 0** |

| Texte mit mindestens einem wesentlichen Fehler laut Einzelurteil | Muse | Qwen 3.8 | Qwen 4 |
|---|---:|---:|---:|
| Wissen | 1/20 | 0/20 | 11/20 |
| Zusammenfassungen | 0/6 | 0/6 | 3/6 |
| LinkedIn-Beiträge | 0/4 | 2/4 | 3/4 |
| Praktische Texte | 0/4 | 1/4 | 0/4 |

**Wissen.** Qwen 3.8 lag nach Punkten in 16 von 20 Fällen vorn. Die Einzelprüfer gaben ihm im Mittel 24,05 von 25 Punkten für sachliche Richtigkeit, Muse 18,80. Bei Struktur und Klarheit lag Muse mit 9,20 von 10 vor Qwen 3.8 mit 8,60. Muse hatte einen wesentlichen Fehler in einer der beiden Antworten zur mRNA-Frage. Kleinere Ungenauigkeiten zählen in der Fehlertabelle nicht mit.

**Zusammenfassungen.** Alle sechs Einzelwertungen gingen an Qwen 3.8. Im Paarvergleich gewann Muse fünfmal, einmal gab es Gleichstand. Bei *The Agent Company* gefiel dem Paarprüfer unter anderem, dass Muse die Grenzen des Vergleichs bei unterschiedlichen Softwareversionen erläuterte. Beide Profile blieben in der Einzelprüfung ohne wesentlichen Fehler. Das garantiert keine durchgehend exakte Wiedergabe.

**LinkedIn.** Die vier Muse-Beiträge waren mit 523 bis 540 Wörtern durchweg länger als die von Qwen 3.8 mit 435 bis 467. Für Verdichtung und Format erhielt Muse im Schnitt 3,5 von 5 Punkten, Qwen 3.8 jeweils 5. Je zwei Einzelwertungen gingen an jedes Profil. Im Beitrag zur Wertschöpfung (Seed 314159) schrieb Qwen 3.8 „ohne dass die Zahl abgeschlossener Aufgaben oder eine gemessene Qualität anstieg“. Muse schrieb „Inhalt und Qualität wurden nicht gemessen.“ Dem Paarprüfer war wichtig, dass fehlende Messung und ausbleibende Verbesserung verschiedene Aussagen sind. Daraus folgt noch keine persönliche Freigabe zur Veröffentlichung.

**Praktische Texte.** Bei der Entscheidungsvorlage und dem Bibliotheksartikel überzeugte Muse in jeder Wiederholung gegen beide anderen Profile. Als mit höchstens kleinen Änderungen verwendbar galten 4/4 Fassungen von Muse, 3/4 von Qwen 3.8 und 2/4 von Qwen 4. In einer Vorlage schreibt Muse „180 gepaarte Aufgaben je Dokumentart“, zählt direkt danach aber korrekt dreimal 60 auf. Hier muss „je Dokumentart“ entfallen. Die vier Texte stammen aus zwei bekannten Kalibrierungsaufgaben. Für eine belastbare Empfehlung zu neuen Aufträgen fehlen unabhängige Fälle.

## Weshalb Punkte und Textwahl auseinandergehen

In **19 der 31 entschiedenen Paare** mit Qwen 3.8 fiel die Wahl auf den Text mit weniger Punkten. Das war jeweils Muse. Bei Qwen 4 erhielt Muse durchgehend mehr Punkte und verlor zwei Paarvergleiche. Zwei Beispiele zeigen, was bei der Wahl zwischen Muse und Qwen 3.8 den Ausschlag gab.

1. **Ein erkannter Fehler wiegt unterschiedlich schwer.** Bei der Frage zum Datenleck (Seed 42) geht es um 200 Kombinationen. Qwen 3.8 schrieb „Zwanzig Kombinationen aus Modelltyp und Hyperparametern“. Der Einzelprüfer vermerkte den Zahlenfehler, hielt die Erklärung des Auswahleffekts für richtig und vergab 95 Punkte. Muse nannte die korrekte Zahl und erhielt 89 Punkte. Abzüge gab es unter anderem für die pauschale Behauptung, eine verschachtelte Kreuzvalidierung beseitige die genannten Fehlerquellen. Der Paarprüfer bevorzugte Muse wegen der richtigen Größenordnung und der klaren Trennung von Auswahlverfahren und später trainiertem Modell.
2. **Eine andere Prüfung entdeckt eine mögliche Sinnverschiebung.** Bei der MIT-Sloan-Zusammenfassung (Seed 42) erhielt Qwen 3.8 ohne vermerkten Sachfehler 93 Punkte. An der Stelle zum direkten Fußabdruck heißt es „Zudem sinken Emissionen“. Der Paarprüfer konnte das als absoluten Rückgang lesen. Muse traf mit „wachsend, aber begrenzt“ die im Material beschriebene Entwicklung genauer. Für Muse gab es 84 Punkte, unter anderem weil „ihre Netto-Null-Ziele aus den Augen verloren hätten“ mehr über die Absichten der Unternehmen aussagt, als ihr dokumentierter Rückstand hergibt.

Die Prüfer haben also zum Teil andere Stellen bemerkt oder ihnen unterschiedliches Gewicht gegeben. Auch die Strenge früherer und heutiger Einzelprüfer kann sich unterscheiden. Die Daten trennen diese Einflüsse nicht.

**Die Reihenfolge verdient eine Kontrolle.** Stand Muse zuerst, gewann es gegen Qwen 3.8 in 15/15 und gegen Qwen 4 in 17/17 Fällen. An zweiter Stelle gewann es immer noch 13/19 bzw. 15/17. Alle 136 vorgelegten Textkopien wurden mit den Originalen abgeglichen. Die Seiten wurden zufällig zugewiesen, jedes Paar aber nur in einer Reihenfolge geprüft. Ein Positionseffekt ist möglich. Wie stark er ist, lässt sich so nicht messen. Die 68 Paarurteile betreffen dieselben 34 Muse-Texte.

## Code, Logs und Entscheidungen aus Dokumenten

Die Tabelle zählt vollständig abgenommene Versuche unter allen geplanten. Dafür müssen Abschluss, technische Prüfungen und bei Berichten auch die Quellenprüfung stimmen. Vorzeitig beendete Versuche bleiben im Nenner. Sie bekommen keine fiktive Inhaltsnote.

| Aufgabe | Muse | Qwen 3.8 | Qwen 4 |
|---|---:|---:|---:|
| Code direkt | 6/6 | 6/6 | 1/6 |
| Code mit Mini | 6/6 | 5/6 | 4/6 |
| Code mit Pi | 6/6 | 5/6 | 1/6 |
| Code mit Mirror | 6/6 | 6/6 | 0/6 |
| Code mit Vibe | 6/6 | 5/6 | 0/6 |
| **Code insgesamt** | **30/30** | **27/30** | **6/30** |
| Loganalysen | 6/12 | 5/12 | 0/12 |
| Dokumententscheidungen | 3/10 | 5/10 | 0/10 |

**Code.** Muse bestand alle Artefakttests und alle vollständigen Abnahmen. Die drei Aufgaben betrafen einen Cache, eine Paginierung und eine PHP-Migration. Für diese eng umrissenen Aufgaben genügte die direkte Antwort. Muse brauchte dafür im Median 79 Sekunden, mit Mini 102, Pi 130, Mirror 167 und Vibe 196 Sekunden, jeweils über sechs Versuche. Ob ein Harness bei größeren Änderungen hilft, bleibt offen. Bei Qwen 4 endete beispielsweise kein Mirror-Versuch regulär.

**Logs.** Muse identifizierte in allen zwölf Berichten die richtige Hauptursache und den richtigen Stand der Wiederherstellung. Elf bestanden die ergänzende Quellenprüfung. Sechs erfüllten auch den formalen Auftrag vollständig. Bei vier fehlte die geforderte Belegfolge für die Ursachenkette, bei zwei Angaben zur Unsicherheit und bei einem die korrekte Zurückweisung einer falschen Spur. Ein Bericht verfehlte zwei Prüfungen. Im Fall der abweichenden Systemuhr schloss Muse zudem jede vorherige Datenbankverarbeitung aus. Belegt war, dass der Zahlungsanbieter die Anfrage nicht erhalten hatte. Ein allgemeiner Datenbankzustand sagt wenig über diese einzelne Anfrage.

**Dokumente.** Alle zehn Muse-Berichte trafen die richtige Kernentscheidung einschließlich der Ausschlussgründe. Sechsmal durfte nur die Region North starten. Viermal lautete die Lieferantenwahl Atlas mit Boreal als Reserve. Neun Berichte bestanden die Quellenprüfung. Einmal bezeichnete Muse die gesamten Jahreskosten von Cedar als „Kostenvorteil von 1.080.000 EUR“. Gegenüber Atlas betrug der Vorteil 60.000 Euro. Auch ein korrekter Zuschlag schützt vor einem gravierenden Begründungsfehler nicht.

| Ergänzende Quellenprüfung | Muse | Qwen 3.8 | Qwen 4 |
|---|---:|---:|---:|
| Loganalysen, bestanden / inhaltlich prüfbar | 11/12 | 12/12 | 0/2 |
| Dokumente, bestanden / inhaltlich prüfbar | 9/10 | 9/9 | 1/4 |

Kleine Nenner entstehen, wenn kein auswertbarer Bericht vorlag. Beide wesentlichen Quellenfehler von Muse betrafen Versuche, die schon eine automatische Prüfung verfehlt hatten.

### Warum bei Dokumenten nur drei vollständige Abnahmen übrig bleiben

Bei der Lieferantenauswahl bestand Muse einmal vollständig. Bei den übrigen drei Versuchen fehlten eine vorgeschriebene Maßnahme zur Neubewertung, eine Pflichtfundstelle oder beides.

Beim Rollout bestanden zwei von sechs Versuchen. **Vier weitere scheiterten ausschließlich an zusätzlichen Belegen.** Die [Rollout-Prüfung](../local_llm_benchmark/multi_format_document_analysis.py) verlangt in der Konfliktauflösung die exakt hinterlegte Menge von Fundstellen. Muse lieferte alle Pflichtfundstellen und ergänzte etwa konkrete Tabellenzeilen für die betroffenen Regionen.

Für eine Kontrollrechnung wurden in Kopien im Arbeitsspeicher nur diese zusätzlichen, bekannten Fundstellen entfernt. Alle vier Berichte bestanden daraufhin dieselbe Prüfung. Damit ergäben sich für Muse rechnerisch **7/10** vollständige Dokumentabnahmen. Bei beiden Qwen-Profilen hätte das Entfernen zusätzlicher Rollout-Belege allein keine weitere Abnahme ermöglicht. Die offiziellen Ergebnisse bleiben **3/10, 5/10 und 0/10**. Wer Dokumentverständnis beurteilen will, sollte vor einem künftigen Lauf festlegen, wann zusätzliche, sachlich passende Belege zulässig sind.

## Wartezeit und Ausfälle

Muse schloss 86/86 Versuche regulär ab, Qwen 3.8 schaffte 85/86 und Qwen 4 58/86. Bei Qwen 3.8 lief ein Vibe-Versuch ins Zeitlimit. Bei Qwen 4 gab es elf Speicherstopps, 15 Aufgabenlimits, einen Verbindungsfehler und eine externe Unterbrechung. Die folgenden Mediane in Sekunden berücksichtigen nur beidseitig abgeschlossene Versuche. Sie messen die Zeit bis zur fertigen Antwort einschließlich Werkzeugen, ohne Prüfung und Nacharbeit.

| Aufgabe | Gemeinsam mit 3.8 | Muse / 3.8 | Gemeinsam mit 4 | Muse / 4 |
|---|---:|---:|---:|---:|
| Wissen | 20 | 163 / 153 | 20 | 163 / 40 |
| Zusammenfassungen | 6 | 291 / 272 | 6 | 291 / 79 |
| LinkedIn | 4 | 360 / 368 | 4 | 360 / 189 |
| Praktische Texte | 4 | 361 / 413 | 4 | 361 / 118 |
| **Alle Texte** | **34** | **213 / 206** | **34** | **213 / 46** |
| Code | 29 | 164 / 302 | 14 | 102 / 140 |
| Logs | 12 | 236 / 207 | 3 | 230 / 259 |
| Dokumente | 10 | 143 / 144 | 7 | 138 / 489 |

Unter den 29 beidseitig abgeschlossenen Codeversuchen mit Qwen 3.8 war Muse 25-mal schneller und bestand 29 gegenüber 27 Abnahmen. Bei den 14 gemeinsamen Abschlüssen mit Qwen 4 waren es 14 gegenüber sechs Abnahmen. Der Unterschied bleibt auch dann sichtbar, wenn man abgebrochene Versuche ausklammert.

## Was als Nächstes zu prüfen wäre

Für die persönliche Modellwahl wäre ein kleiner Lesetest mit vertauschter Reihenfolge besonders aufschlussreich. Die sechs Zusammenfassungen bieten sich an, weil dort die Einzelpunkte und die Paarurteile so deutlich auseinandergehen. Zuerst getrennt festhalten, welche Fassung als Grundlage taugt und welche Korrekturen zwingend sind. Danach die strittigen Stellen am Ausgangstext prüfen. So ließe sich untersuchen, ob der bevorzugte Entwurf tatsächlich weniger Nacharbeit erfordert.

## Grundlage und Grenzen

- Der [vorab vereinbarte Messplan](../docs/muse-glimmer-1.5-suite-v0.1.md) umfasst 43 Kombinationen aus Aufgabe und Ablauf mit zwei Seeds. Alle drei Profile nutzen xhigh, 131.072 Kontexttokens je Anfrage, Temperatur 1, top_p 0,95, kein Token-Gesamtlimit und 60 Minuten je Versuch. Mirror hat zusätzlich 600 Sekunden je Anfrage.
- Muse lief als `muse-glimmer-1.5:latest` mit MLX, NVFP4, DFlash2 und top_k 64 auf Ollama 0.40.25. Die [archivierten Qwen-Systeme](qwen4-vs-qwen38-v0.1.md) nutzten top_k 20 und Ollama 0.40.17 bzw. 0.40.22. Modellpakete und Mini-Versionen unterscheiden sich. Nach einer fehlgeschlagenen technischen Probe bekam Muse vor Messbeginn für die 16 Mini-Versuche einen zusätzlichen Hinweis zur reinen JSON-Ausgabe. Alle fünf neuen Proben bestanden. Der Vergleich gilt für diese installierten Konfigurationen.
- Nach den [gemeinsamen Bewertungsregeln](../docs/comprehensive-evaluation-v0.1.md) wurden die 34 Muse-Einzelurteile vor den Paarvergleichen gesichert. Dazu kamen 22 Quellenprüfungen, 68 neue Paarurteile und die Abnahmeergebnisse der 30 Codeversuche. Die historischen Einzelurteile und 34 früheren Qwen-Paare blieben unverändert, einschließlich des dokumentierten Qwen-4-Nachholversuchs. Für die Qualitätsauswertung wurden keine neuen Kandidaten erzeugt.
- Die Einzelurteile verteilten sich auf vier Codex-Prüfer. Der Hauptprüfer kannte die Vorgeschichte und prüfte auch die strukturierten Berichte. Drei weitere Codex-Prüfer erhielten die Paare in frischen Kontexten mit anonymisierten Fassungen, ohne Einzelpunkte und Laufzeiten. Jedes Paar erhielt genau ein Urteil. Dieselbe Muse-Fassung konnte trotz neuer Kennung wiedererkannt werden. Die Maskierung ist begrenzt. Es liegen keine menschlichen Muse-Urteile vor.
- Die bekannten Entwicklungsaufgaben und zwei Wiederholungen erlauben keine belastbare Schätzung der Fehlerquote bei neuen Aufträgen. Die [auswertbaren Daten](muse-glimmer-1.5-vs-qwen-v0.1.json) enthalten Einzelstände, Abnahmen, Laufzeiten und Paarentscheidungen für die drei Profile. Die Aufgabenfamilien bleiben getrennt.

<details>
<summary>Alle 43 Kombinationen mit beiden Wiederholungen</summary>

Jede Zelle zeigt zuerst Seed 42 und dann Seed 314159. ⚠ kennzeichnet einen Text mit mindestens einem wesentlichen Fehler. Die letzten beiden Spalten nennen jeweils die bevorzugte Fassung im direkten Vergleich mit Muse. „Gleich“ steht für einen Gleichstand.

| Auftrag | Muse | Qwen 3.8 | Qwen 4 | Muse gegen 3.8 | Muse gegen 4 |
|---|---:|---:|---:|---|---|
| Antibiotikaresistenzen | 81,5 / 86 | 90 / 97 | 75,5 / 71,5 ⚠ | Muse / 3.8 | Muse / Muse |
| Konfidenzintervalle | 88,5 / 92 | 95,5 / 89,5 | 79,5 / 74 ⚠ | Muse / Muse | Muse / Muse |
| Konfidenzintervalle im Transfer | 97 / 88 | 59 / 95,5 | 59 / 80 | Muse / Muse | Muse / Muse |
| Verteilte Zahlungen | 87 / 89 | 88 / 89,5 | 77,5 / 80,5 | Muse / Muse | Muse / 4 |
| Zinsen und Inflation | 84 / 84 | 88 / 95,5 | 69,5 ⚠ / 63 ⚠ | Muse / Muse | Muse / Muse |
| Screening und Bayes | 88 / 88 | 94,5 / 94,5 | 72 ⚠ / 73 ⚠ | Muse / gleich | Muse / Muse |
| Datenleck bei der Evaluation | 89 / 84,5 | 95 / 95 | 82 / 76,5 | Muse / Muse | Muse / Muse |
| mRNA-Impfstoff | 79 ⚠ / 87 | 96 / 99 | 72 ⚠ / 63,5 ⚠ | 3.8 / Muse | Muse / Muse |
| RAG und Belegtreue | 84 / 83 | 97 / 97 | 79,5 / 71 ⚠ | gleich / 3.8 | 4 / Muse |
| Stromversorgung | 85 / 84 | 69 / 81,5 | 61,5 ⚠ / 65 ⚠ | Muse / Muse | Muse / Muse |
| METR | 84,5 / 92,5 | 90,5 / 95 | 61 ⚠ / 69 | gleich / Muse | Muse / Muse |
| MIT Sloan | 84 / 89 | 93 / 97 | 78 / 68 | Muse / Muse | Muse / Muse |
| The Agent Company | 82,5 / 79 | 91 / 93 | 50,5 ⚠ / 63 ⚠ | Muse / Muse | Muse / Muse |
| Softwareagenten | 75 / 80 | 86,5 / 73 ⚠ | 64 ⚠ / 62 ⚠ | Muse / Muse | Muse / Muse |
| KI und Wertschöpfung | 76 / 76,5 | 88,5 / 73,5 ⚠ | 60,5 ⚠ / 64,5 | Muse / Muse | Muse / Muse |
| Entscheidungsvorlage | 88,75 / 85 | 85 / 61,25 ⚠ | 80 / 68,75 | Muse / Muse | Muse / Muse |
| Bibliotheksartikel | 83,75 / 97,5 | 95 / 83,75 | 71,25 / 85 | Muse / Muse | Muse / Muse |

Bei Code und Berichten bedeutet „Ja“ vollständig abgenommen und „Nein“ regulär abgeschlossen, aber mindestens eine Prüfung verfehlt. Bei vorzeitigem Ende steht stattdessen der Grund. „Extern“ bezeichnet die Unterbrechung des Qwen-4-Nachholversuchs.

| Auftrag | Ablauf | Muse | Qwen 3.8 | Qwen 4 |
|---|---|---|---|---|
| Cache | Direkt | Ja / Ja | Ja / Ja | Ja / Nein |
| Cache | Mini | Ja / Ja | Nein / Ja | Speicher / Aufgabenlimit |
| Cache | Mirror | Ja / Ja | Ja / Ja | Speicher / Speicher |
| Cache | Pi | Ja / Ja | Ja / Nein | Speicher / Ja |
| Cache | Vibe | Ja / Ja | Ja / Zeitlimit | Speicher / Speicher |
| Pagination | Direkt | Ja / Ja | Ja / Ja | Nein / Nein |
| Pagination | Mini | Ja / Ja | Ja / Ja | Ja / Ja |
| Pagination | Mirror | Ja / Ja | Ja / Ja | Speicher / Speicher |
| Pagination | Pi | Ja / Ja | Ja / Ja | Extern / Aufgabenlimit |
| Pagination | Vibe | Ja / Ja | Ja / Ja | Nein / Aufgabenlimit |
| PHP-Migration | Direkt | Ja / Ja | Ja / Ja | Nein / Nein |
| PHP-Migration | Mini | Ja / Ja | Ja / Ja | Ja / Ja |
| PHP-Migration | Mirror | Ja / Ja | Ja / Ja | Speicher / Verbindung |
| PHP-Migration | Pi | Ja / Ja | Ja / Ja | Nein / Aufgabenlimit |
| PHP-Migration | Vibe | Ja / Ja | Ja / Ja | Nein / Aufgabenlimit |
| Checkout | Mini | Ja / Ja | Nein / Ja | Aufgabenlimit / Aufgabenlimit |
| Checkout | Pi | Nein / Ja | Nein / Ja | Nein / Nein |
| Uhrabweichung | Mini | Nein / Nein | Ja / Ja | Speicher / Aufgabenlimit |
| Uhrabweichung | Pi | Ja / Nein | Nein / Nein | Nein / Aufgabenlimit |
| Warteschlange | Mini | Ja / Ja | Nein / Nein | Aufgabenlimit / Aufgabenlimit |
| Warteschlange | Pi | Nein / Nein | Ja / Nein | Speicher / Aufgabenlimit |
| Rollout | Kanonisch | Ja / Nein | Ja / Ja | Nein / Nein |
| Rollout | Mini | Nein / Ja | Ja / Ja | Nein / Aufgabenlimit |
| Rollout | Pi | Nein / Nein | Ja / Nein | Nein / Nein |
| Lieferantenauswahl | Mini | Ja / Nein | Nein / Nein | Nein / Nein |
| Lieferantenauswahl | Pi | Nein / Nein | Nein / Nein | Aufgabenlimit / Aufgabenlimit |

</details>
