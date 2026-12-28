# Nemotron Labs Cascade 3 im Vergleich mit Qwen 3.8 und Qwen 4

**26. Dezember 2026 · 25 Aufgaben · 43 Kombinationen aus Aufgabe und Ablauf · zwei Durchläufe je Kombination**

**Cascade 3 lohnt sich in diesem Test vor allem für kleine, automatisch prüfbare Codeänderungen mit Mini.** Alle sechs Versuche bestanden, bei direkter Ausgabe nur zwei. Für Wissensfragen, Zusammenfassungen und Texte aus mehreren Quellen würde ich unter den drei Profilen Qwen 3.8 wählen. Cascade antwortete deutlich schneller, erforderte aber häufig sachliche Korrekturen.

[Einzelwerte und Paarentscheidungen als JSON](cascade-3-vs-qwen-v0.1.json) · [Messplan und Profil](../docs/cascade-3-suite-v0.1.md) · [Bewertungsmethode](../docs/comprehensive-evaluation-v0.1.md)

## Was bekommt man für die Wartezeit?

Bei den 34 direkten Textaufträgen endete der Versuch im Median nach **29 Sekunden mit Cascade**, 206 Sekunden mit Qwen 3.8 und 46 Sekunden mit Qwen 4. Eine Cascade-Antwort blieb leer. Betrachtet man nur die 33 Aufträge mit Text auf allen drei Seiten, ergeben sich rund **29, 200 und 45 Sekunden**. Cascade war in jeweils 30 dieser 33 Vergleiche schneller als die jeweilige Referenz. Die Zeit für Prüfung und Nacharbeit wurde nicht gemessen.

Die Tabelle zeigt Mittelwerte auf der jeweiligen Skala bis 100. In Klammern steht die Zahl der Texte mit mindestens einem wesentlichen Fehler laut Einzelurteil. Kleinere Ungenauigkeiten zählen hier nicht. Die beiden praktischen Fälle sind Kalibrierungsaufgaben.

| Textaufträge | Je Profil | Cascade 3 | Qwen 3.8 | Qwen 4 |
|---|---:|---:|---:|---:|
| Wissen | 20 | 59,40 (14) | 90,30 (0) | 72,30 (11) |
| Zusammenfassungen | 6 | 57,92 (6) | 93,25 (0) | 64,92 (3) |
| LinkedIn-Beiträge | 4 | 34,13 (3 und 1 leer) | 80,38 (2) | 62,75 (3) |
| Praktische Texte | 4 | 40,00 (4) | 81,25 (1) | 76,25 (0) |

**Wissen.** Beide Cascade-Antworten zum Screening berechnen 90 tatsächlich Erkrankte unter 585 positiven Befunden korrekt. Eine nennt die Überdiagnose anschließend eine „Fehldiagnose“. Das verwischt einen wichtigen Unterschied. Ein Befund kann zutreffen und wäre ohne Screening trotzdem nie zu einem gesundheitlichen Problem geworden. Bei der Zahlungsaufgabe versprechen beide Fassungen eine zu weit reichende Garantie für einen externen Dienst. Über alle zehn Fragen waren laut Rubrik zehn Antworten mindestens brauchbar, darunter eine gute. Ein solches Urteil schließt Korrekturbedarf ein.

**Zusammenfassungen.** Bei MIT Sloan wird vorhandener Kernkraftstrom an ein Rechenzentrum umgeleitet. Andere Verbraucher brauchen deshalb Ersatzstrom. Eine Fassung lässt das Rechenzentrum, die andere das Kraftwerk selbst diesen Strom beziehen. Im METR-Paper verdoppelt sich der geschätzte Zeithorizont im untersuchten Zeitraum etwa alle 207 Tage. Cascade schreibt in c046, die Zeitintervalle „halvierten“ sich. Im anderen Versuch c003 zählte die Prüfung 1.001 Wörter bei einer Grenze von 1.000. Die Antwort erhielt schon vor Anwendung der Obergrenze von 59 nur 56,5 Punkte, mit null Punkten für Verdichtung.

**LinkedIn.** Ein regulär beendeter Aufruf zum Thema Coding-Agenten lieferte keinen Text (c015, null Punkte). Auch die drei übrigen Fassungen enthielten wesentliche Fehler. In c057 werden aus 34 Prozent Zuwachs für weniger erfahrene Supportkräfte 43 Prozent. Vergleicht man nur die drei Positionen mit geliefertem Beitrag, erreicht Cascade 45,50 Punkte, Qwen 3.8 erreicht 78,33 und Qwen 4 erreicht 62,33.

**Praktische Texte.** Mit höchstens kleinen Korrekturen verwendbar waren 0/4 bei Cascade, 3/4 bei Qwen 3.8 und 2/4 bei Qwen 4. Drei Cascade-Fassungen boten eine bedingte Grundlage zum Weiterarbeiten. In der Entscheidungsvorlage c085 erklärt Cascade die Qualitätsanforderung für erfüllt. Insgesamt waren zwar nur 6 von 180 Aufgaben fehlerhaft, aber alle sechs Fehler betrafen die 60 gemischten Akten. Für jede Dokumentart galt eine Grenze von fünf Prozent. In einem Bibliotheksartikel werden 240 Antwortende zu 240 Angesprochenen. Tatsächlich wurde die doppelte Zahl angesprochen. Der andere Beitrag schreibt den längeren Öffnungszeiten einen eindeutigen Besucherzuwachs zu, obwohl die Daten Eintritte zählen und zeitgleich weitere Änderungen stattfanden.

## Wie oft fiel die direkte Wahl auf Cascade?

Punkte und Paarurteile wurden getrennt festgehalten. Jeder Vergleich betrifft denselben Auftrag, Ablauf und Seed. Die drei Zahlen bedeuten jeweils **Cascade bevorzugt / Qwen bevorzugt / gleichauf**.

| Bereich | Gegen Qwen 3.8 | Gegen Qwen 4 |
|---|---:|---:|
| Wissen | 0 / 20 / 0 | 0 / 18 / 2 |
| Zusammenfassungen | 0 / 6 / 0 | 2 / 4 / 0 |
| LinkedIn | 0 / 4 / 0 | 0 / 4 / 0 |
| Praktische Texte | 0 / 4 / 0 | 0 / 4 / 0 |
| **Alle Textaufträge** | **0 / 34 / 0** | **2 / 30 / 2** |

Beide Siege gegen Qwen 4 betrafen **dieselbe Aufgabe**, die Zusammenfassung von *TheAgentCompany*. Qwen 4 stellte die Verwertbarkeit der Ergebnistabelle infrage und ließ Details aus. Cascade vermittelte mehr von den Ergebnissen, setzte aber in einer Fassung den Teilpunktwert sprachlich mit einer Erfolgsrate gleich und stellte eine Erklärung durch Trainingsdaten als belegt dar. Auch die bevorzugte Fassung braucht einen Faktencheck.

Bei 66 der 68 neuen Paare gab es eine eindeutige Präferenz. Zweimal gewann der Text mit weniger Punkten. Beide Abweichungen betreffen denselben Auftrag zum Vergleich zweier Lernstudien, Seed 42. Cascade kam auf 60 Punkte. Beide Qwen-Antworten überschritten die 800-Wörter-Grenze und erhielten deshalb je 59 Punkte, vor der Deckelung 85 bzw. 74. Beim direkten Lesen erklärten sie besser, warum unterschiedliche Signifikanzurteile noch keinen Unterschied zwischen den Studien beweisen. Keine Einzelwertung wurde nachträglich geändert.

## Was funktionierte bei Code und Werkzeugen?

| Bereich | Cascade 3 | Qwen 3.8 | Qwen 4 |
|---|---:|---:|---:|
| Regulär beendete Versuche insgesamt | 80/86 | 85/86 | 58/86 |
| Code vollständig abgenommen | 21/30 | 27/30 | 6/30 |
| Loganalysen vollständig abgenommen | 0/12 | 5/12 | 0/12 |
| Dokumententscheidungen vollständig abgenommen | 0/10 | 5/10 | 0/10 |

Eine reguläre Beendigung kann auch eine leere Antwort oder einen unvollständigen Bericht bedeuten. Für Code zählen die vorgeschriebenen Prüfungen und der ordnungsgemäße Ablauf. Bei Logs und Dokumententscheidungen müssen zusätzlich alle wesentlichen Aussagen durch die gelieferten Quellen gestützt sein. Alle geplanten Versuche einschließlich der Ausfälle stehen im Nenner.

| Coding nach Ablauf | Cascade 3 | Qwen 3.8 | Qwen 4 |
|---|---:|---:|---:|
| Direkt | 2/6 | 6/6 | 1/6 |
| Mini | **6/6** | 5/6 | 4/6 |
| Pi | 4/6 | 5/6 | 1/6 |
| Mirror | 4/6 | 6/6 | 0/6 |
| Vibe | 5/6 | 5/6 | 0/6 |

**Mini** ist der projekteigene Harness. Cascade löste damit einen Cache-, einen Paginierungs- und einen PHP-Migrationsauftrag jeweils zweimal. Der Median betrug 289 Sekunden gegenüber 197 bei Qwen 3.8. Ein zusätzlicher Erfolg in sechs Versuchen reicht für eine weitere Probe. Die Stichprobe trägt keine allgemeine Rangfolge. Im [früheren Muse-Vergleich](muse-glimmer-1.5-vs-qwen-v0.1.md) bestand Muse 30/30, mit einem zusätzlichen Hinweis für Mini. Muse war hier kein neuer Vergleichspartner.

**Direkt** fehlte viermal ein erkennbarer Dateianfang. Ob der Code nach manueller Extraktion bestanden hätte, bleibt offen. Bei **Pi** liefen zwei Versuche nach vielen abgewiesenen Werkzeugaufrufen in die Stundengrenze. **Mirror** scheiterte zweimal an öffentlichen Tests. **Vibe** las schon in der [technischen Probe](../docs/cascade-3-vibe-probe-v0.1.md) den richtigen Wert, fügte aber Zeilenpräfix und Codeblock hinzu. Die gesonderte Zulassung ließ diese Probe und die regulären Prüfkriterien unverändert. Alle fünf regulär abgeschlossenen Vibe-Versuche bestanden.

Auch bei Beschränkung auf beidseitig reguläre Codeversuche blieb der Abstand sichtbar. Auf 27 gemeinsamen Positionen mit Qwen 3.8 bestand Cascade 21 und Qwen 3.8 bestand 26 (Median 267 bzw. 302 Sekunden). Auf 13 gemeinsamen Positionen mit Qwen 4 bestanden neun bzw. fünf (241 bzw. 123 Sekunden). Die beiden Teilmengen unterscheiden sich.

### Weshalb null Abnahmen trotz richtiger Kernaussagen?

| Cascade 3 | Geplant | Prüfbarer Bericht | Kernaussage richtig | Ohne wesentlichen Fehler im Freitext | Vollständig abgenommen |
|---|---:|---:|---:|---:|---:|
| Logs | 12 | 6 | 6/6 | 2/6 | 0/12 |
| Dokumententscheidungen | 10 | 5 | 5/5 | 4/5 | 0/10 |

Bei den Logs erkannte Mini in allen sechs Berichten Hauptursache und Erholungsstatus. In c031 wurde aus zwei dokumentierten Anfragen eine Aussage über sämtliche Zahlungen. In c033 taucht eine angeblich erledigte Bestellung auf, die keine Quelle erwähnt. Pi erreichte sechsmal die Grenze von 40 Lesevorgängen, davon jeweils 33 oder 34 wiederholte Zugriffe. Es entstand kein prüfbarer Bericht.

Bei den Dokumenten passten die Freigabe für North und die Auswahl der beiden Anbieter in den vorliegenden Berichten. In allen fünf fehlte mindestens eine geforderte Belegzuordnung im Abschnitt zu widersprüchlichen Quellen. Ein Beleg in der allgemeinen Liste reicht dafür nicht aus. Auch die sechs Berichte ohne wesentlichen Freitextfehler scheiterten bereits an der automatischen Prüfung. Die Gegenprüfung mit den [überarbeiteten Prüfern](automatic-evaluation-audit-v0.1.md) änderte keine Abnahme. Für einen ersten Hinweis sind die Kernaussagen interessant. Vor einer Entscheidung müssen die Belege im Einzelnen geprüft werden.

## Messbedingungen und Grenzen

- Cascade lief als `robit/nemotron-labs-cascade-3-30b-a3b:q8_0` auf Ollama 0.40.25 mit Thinking, Temperatur 1,0 und top_p 0,95. Pro Anfrage waren 131.072 Kontexttokens verfügbar. Pro Versuch galten 60 Minuten ohne Token-Gesamtlimit, bei Mirror zusätzlich 600 Sekunden je Anfrage. Seeds 42 und 314159.
- Die [archivierten Qwen-Versuche](qwen4-vs-qwen38-v0.1.md) mit xhigh liefen auf Ollama 0.40.17 bzw. 0.40.22. Modellpakete, Laufzeitversionen und teils Mini-Stände unterscheiden sich. Qwen 4 enthält die dokumentierte, ebenfalls unterbrochene Ergänzung zu q018. Die 172 historischen Ergebnisse und ihre Bewertungen blieben unverändert.
- 86 Cascade-Versuche in fünf Abschnitten, keine Wiederholung gestarteter Positionen. Drei Zeitlimits (c061, c066, c081), ein Kontextlimit (c038) und zwei Fehler im Zusammenspiel mit den Werkzeugen. Bei c068 lehnte das Gateway einen weiteren Vibe-Aufruf mit HTTP 409 ab. Ein symbolischer Link blockierte außerdem die Sicherung. Der Originalordner blieb separat erhalten. In der Arbeitskopie ersetzte eine lokale, nicht ausführbare Datei mit identischem geprüftem Zielinhalt den Link. Der Versuch zählt als Ausfall. Bei c083 erhielt Mini einen namenlosen Werkzeugaufruf. Die Fortsetzungen begannen bei c069 und c084. Alle 86 abschließenden Bereinigungsprüfungen waren erfolgreich.
- Codex prüfte 34 Einzelantworten, elf gelieferte Berichte und 68 neue Paare. Die Einzelurteile wurden vor den Paarvergleichen mit Prüfsummen gesichert. Die Zuordnung zu den Profilen wurde erst danach für die Auswertung geöffnet. Die Ansichten enthielten zufällige Kennungen. Derselbe Prüfer kannte den Lauf und konnte Texte wiedererkennen. Die Auswertung ist weder unabhängig repliziert noch vollständig verblindet. Es gab keine menschliche Textwahl für Cascade.
- Diese bekannten Entwicklungsaufgaben erlauben vorsichtige Empfehlungen für die gemessenen Konfigurationen. Zwei Seeds ergeben keine zwei unabhängigen Aufgaben. Der Vergleich misst weder die persönliche Freigabe eines Textes noch die Arbeitszeit bis zur verwendbaren Fassung. Es gibt keine Gesamtpunktzahl über die unterschiedlichen Aufgabenarten.

## Anhang mit allen 43 Kombinationen

Je Feld stehen die Ergebnisse für Seed 42 und 314159 in dieser Reihenfolge. Bei Texten sind es Rubrikpunkte. Bei den übrigen Aufgaben bedeutet Ja eine vollständige Abnahme, Nein einen regulären Abschluss ohne Abnahme. Andere Einträge nennen den Grund für den fehlenden regulären Abschluss.

### Einzelpunkte

| Aufgabe | Ablauf | Cascade 3 | Qwen 3.8 | Qwen 4 |
|---|---|---:|---:|---:|
| MIT Sloan und Klima | Direkt | 54 / 62,5 | 93 / 97 | 78 / 68 |
| TheAgentCompany | Direkt | 59,5 / 63,5 | 91 / 93 | 50,5 / 63 |
| METR-Zeithorizont | Direkt | 56,5 / 51,5 | 90,5 / 95 | 61 / 69 |
| Konfidenzintervalle | Direkt | 73,5 / 61 | 95,5 / 89,5 | 79,5 / 74 |
| Lernstudien | Direkt | 60 / 76,5 | 59 / 95,5 | 59 / 80 |
| mRNA | Direkt | 61 / 70 | 96 / 99 | 72 / 63,5 |
| Leitzins | Direkt | 43 / 56 | 88 / 95,5 | 69,5 / 63 |
| Screening | Direkt | 62,5 / 65,5 | 94,5 / 94,5 | 72 / 73 |
| Resistenzen | Direkt | 72 / 49 | 90 / 97 | 75,5 / 71,5 |
| Stromversorgung | Direkt | 47,5 / 54 | 69 / 81,5 | 61,5 / 65 |
| Zahlungssystem | Direkt | 55,5 / 50,5 | 88 / 89,5 | 77,5 / 80,5 |
| ML-Validierung | Direkt | 49 / 57,5 | 95 / 95 | 82 / 76,5 |
| RAG | Direkt | 54 / 70 | 97 / 97 | 79,5 / 71 |
| KI im Unternehmen | Direkt | 51,5 / 44,5 | 88,5 / 73,5 | 60,5 / 64,5 |
| Coding-Agenten | Direkt | 0 / 40,5 | 86,5 / 73 | 64 / 62 |
| Entscheidungsvorlage | Direkt | 41,25 / 27,5 | 85 / 61,25 | 80 / 68,75 |
| Bibliotheksartikel | Direkt | 37,5 / 53,75 | 95 / 83,75 | 71,25 / 85 |

### Abnahmen und Ausfälle

| Aufgabe | Ablauf | Cascade 3 | Qwen 3.8 | Qwen 4 |
|---|---|---:|---:|---:|
| Pagination | Direkt | Ja / Ja | Ja / Ja | Nein / Nein |
| Pagination | Mini | Ja / Ja | Ja / Ja | Ja / Ja |
| Pagination | Pi | Ja / Zeitlimit | Ja / Ja | Unterbrechung / Aufgabenlimit |
| Pagination | Mirror | Ja / Nein | Ja / Ja | Speicher / Speicher |
| Pagination | Vibe | Ja / Ja | Ja / Ja | Nein / Aufgabenlimit |
| Cache | Direkt | Nein / Nein | Ja / Ja | Ja / Nein |
| Cache | Mini | Ja / Ja | Nein / Ja | Speicher / Aufgabenlimit |
| Cache | Pi | Ja / Zeitlimit | Ja / Nein | Speicher / Ja |
| Cache | Mirror | Ja / Ja | Ja / Ja | Speicher / Speicher |
| Cache | Vibe | Ja / Technik | Ja / Zeitlimit | Speicher / Speicher |
| PHP-Migration | Direkt | Nein / Nein | Ja / Ja | Nein / Nein |
| PHP-Migration | Mini | Ja / Ja | Ja / Ja | Ja / Ja |
| PHP-Migration | Pi | Ja / Ja | Ja / Ja | Nein / Aufgabenlimit |
| PHP-Migration | Mirror | Ja / Nein | Ja / Ja | Speicher / Technik |
| PHP-Migration | Vibe | Ja / Ja | Ja / Ja | Nein / Aufgabenlimit |
| Checkout | Mini | Nein / Nein | Nein / Ja | Aufgabenlimit / Aufgabenlimit |
| Checkout | Pi | Nein / Nein | Nein / Ja | Nein / Nein |
| Warteschlange | Mini | Nein / Nein | Nein / Nein | Aufgabenlimit / Aufgabenlimit |
| Warteschlange | Pi | Nein / Nein | Ja / Nein | Speicher / Aufgabenlimit |
| Uhrabweichung | Mini | Nein / Nein | Ja / Ja | Speicher / Aufgabenlimit |
| Uhrabweichung | Pi | Nein / Nein | Nein / Nein | Nein / Aufgabenlimit |
| Rollout | Kanonisch | Nein / Nein | Ja / Ja | Nein / Nein |
| Rollout | Mini | Aufgabenlimit / Zeitlimit | Ja / Ja | Nein / Aufgabenlimit |
| Rollout | Pi | Nein / Nein | Ja / Nein | Nein / Nein |
| Lieferantenauswahl | Mini | Nein / Technik | Nein / Nein | Nein / Nein |
| Lieferantenauswahl | Pi | Nein / Nein | Nein / Nein | Aufgabenlimit / Aufgabenlimit |
