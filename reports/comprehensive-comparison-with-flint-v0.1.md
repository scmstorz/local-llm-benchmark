# Sieben Modellprofile: gemeinsame Qualitätsbewertung mit Flint v0.1

Stand: 10. Dezember 2026. **Flint ist jetzt vollständig in die gemeinsame Auswertung aufgenommen:** sieben Profile mit je 86 geplanten Positionen, insgesamt 602. Die 86 Flint-Positionen sind sämtlich terminal; 77 endeten regulär. Die früheren 516 Positionen und ihre eingefrorenen Qualitätsurteile bleiben unverändert.

**Für deine Wissens- und Textarbeit bleiben Qwen xhigh und Gemma die naheliegenden ersten Modelle. Flint ist vor allem mit Pi, Mirror und Vibe beim Coding interessant:** dort 18/18 akzeptierte Versuche. Seine schwächere Gesamtquote von 20/30 wird wesentlich durch direkte Lieferung und Mini begrenzt. Es gibt keinen universellen Sieger. Alle ungerundeten Werte und Fall-/Ablauf-/Seed-Ergebnisse stehen in der [JSON-Datei](comprehensive-comparison-with-flint-v0.1.json).

**Wichtige Vergleichsgrenze:** Flint lief mit 262.144 Kontexttokens und neuer Mini-Thinking-History, die sechs bisherigen Profile mit 131.072 und ihrer vorherigen History. Verglichen werden konkrete installierte Konfigurationen. Das isoliert weder den Modelleffekt noch den Kontexteffekt; der größere Kontext allein belegt keine bessere Qualität und macht diesen Vergleich zu keinem Langkontexttest.

## Empfehlung für deinen Alltag

| Deine Aufgabe | Erste Wahl aus dieser Messung | Begründung / Grenze |
|---|---|---|
| Schwierige Wissensfragen, Quellen sachlich einordnen | Qwen 3.8 xhigh | 90,30/100; kein wesentlicher Sachfehler in 20 Wissensantworten. Keine Garantie für neue Fälle. |
| Dichte Dokument-/Paper-Zusammenfassungen | Qwen 3.8 xhigh; Gemma als schnellere Alternative | 93,25 gegenüber 89,92; Qwen gewinnt alle 36 direkten Zusammenfassungs-Paarurteile. |
| Deutsche Dokumenttexte, die möglichst versandfertig sein sollen | Gemma 4 | 4/4 praktisch brauchbar, gute Sprache/Struktur, 1,4 min Median; nur zwei bekannte Kalibrierungsfälle. |
| Quellengebundene argumentierende Posts | Qwen als Ausgangspunkt, anschließend Quellen- und Schlussfolgerungsprüfung | Kein Profil rechtfertigt ungeprüfte Übernahme. Flint zeigt hier punktuell bessere Paarurteile als sein Punktmittel vermuten lässt. |
| Coding auf diesen drei kleinen Fällen | Inkling max; Qwen als zweite breite Option | 29/30 bzw. 27/30 akzeptiert. Kein Nachweis für große autonome Projekte. |
| Flint gezielt beim Coding einsetzen | Pi, Mirror oder Vibe | Je 6/6 akzeptiert; 18/18 zusammen. Direkt 0/6 und Mini 2/6 zeigen vor allem Liefer-/Protokollprobleme. |
| Strukturierte Log-/Dokumentberichte | Inkling oder Qwen; Flint mit Pi als interessante Alternative | Flint Pi-Logs 3/6 und Pi-Rollout 2/2; fachliche Richtigkeit und vollständiger Berichtvertrag bleiben getrennt. |

Gemmas praktische Stärke gilt für direkte Textproduktion aus bereitgestellten Dokumenten. Ein autonomer Ablauf mit Recherche, Werkzeugen, Review und Überarbeitung ist damit nicht mitbewertet. Bolt liefert ebenfalls 4/4 brauchbare praktische Texte, braucht dort aber 11,5 min Median; Gemma 1,4 min. Ornith bleibt ein interessanter schneller Textkandidat, hat aber 3/4 unmittelbar brauchbare praktische Fassungen. Die kleine Stichprobe begründet keine präzise Rangfolge aller Alltagstexte.

## Textqualität

| Profil | Zusammenfassungen /100 | Wissensfragen /100 | Quellengebundene Kurztexte /100 | Praktische Texte (Kalibrierung) /100 | Praktisch geliefert brauchbar |
|---|---|---|---|---|---|
| Flint 1.1 | 76,25 | 73,40 | 66,00 | 72,50 | 0/4 |
| Gemma 4 | 89,92 | 85,35 | 67,62 | 85,31 | 4/4 |
| Inkling max | 77,67 | 83,62 | 69,00 | 60,00 | 0/4 |
| Nemotron Bolt | 87,75 | 83,08 | 69,25 | 82,50 | 4/4 |
| Nemotron Lightning | 38,50 | 68,45 | 59,75 | 63,75 | 0/4 |
| Ornith 1.5 | 79,92 | 82,03 | 78,62 | 86,25 | 3/4 |
| Qwen 3.8 xhigh | 93,25 | 90,30 | 80,38 | 81,25 | 3/4 |

Je Profil: 6 Zusammenfassungen, 20 Wissensantworten, 4 quellengebundene Kurztexte und 4 praktische Texte. Gleiche Fall-/Ablauf-/Seed-Menge innerhalb jeder Familie. Die praktischen Texte bleiben Kalibrierungsmaterial. Die vier Rubrikmittel werden nicht zu einem Universalwert gemittelt. Ein hoher Inhaltswert ersetzt keine brauchbare gelieferte Fassung.

## Was Flint bei Texten zeigt

- **Wissen:** 73,40/100, sieben von 20 Antworten mit wesentlichem Sachfehler. Beispiele sind die Verwechslung von Leitzins und Endkundenkreditzins, fehlerhafte Erklärung von Abregelung sowie zu starke Exactly-once-Garantien bei verteilten Zahlungen. Das sind inhaltliche Unterschiede, nicht bloß Stilpräferenzen. Qwen erzielt 90,30 ohne wesentlichen Sachbefund in diesen 20 Antworten.
- **Zusammenfassungen:** 76,25/100, zwei von sechs mit wesentlichem Fehler. Qwen gewinnt alle sechs direkten Vergleiche mit Flint, Gemma fünf bei einem Gleichstand. Flint ist hier mit 1,6 min Median kürzer unterwegs als Qwen mit 4,5 min, liefert aber schwächere Fassungen.
- **Praktische deutsche Texte:** 72,50/100, keine festgestellte schwere entscheidungsverändernde Falschbehauptung, trotzdem 0/4 als geliefert brauchbar. Alle vier sind bedingt nutzbare Redaktionsgrundlagen. Sie benötigen erhebliche Sprachkorrekturen und stärkere Synthese; sie erzählen die Dokumente zu sehr nacheinander nach. Durchschnittlich Sprache 2/4, Lesefluss 2/4 und Grammatik 2/4; Gemma 3,75/4 bei diesen Merkmalen. Redaktion wurde vorgeschlagen, aber weder durchgeführt noch zeitlich gemessen.
- **Quellengebundene Kurztexte:** 66,00/100, ein wesentlicher Fehler in vier Texten. Gleichzeitig gewinnt Flint 15 von 24 direkten Vergleichen gegen die alten Fassungen. Gerade hier ergibt sich keine einfache einheitliche Rangfolge.

## Flint im direkten Textvergleich

Angaben aus Flints Sicht: **Siege–Niederlagen–Gleichstände**. Je Gegenprofil 6/20/4/4 Vergleiche entsprechend den Spalten.

| Gegenprofil | Zusammenfassungen | Wissen | Kurze Quellentexte | Praktische Texte |
|---|---|---|---|---|
| Gemma 4 | 0–5–1 | 4–15–1 | 3–1–0 | 0–4–0 |
| Inkling max | 2–4–0 | 3–17–0 | 3–1–0 | 3–1–0 |
| Nemotron Bolt | 1–5–0 | 6–14–0 | 2–2–0 | 0–3–1 |
| Nemotron Lightning | 5–0–1 | 12–6–2 | 3–1–0 | 3–1–0 |
| Ornith 1.5 | 2–4–0 | 4–15–1 | 3–1–0 | 1–3–0 |
| Qwen 3.8 xhigh | 0–6–0 | 3–17–0 | 1–3–0 | 1–3–0 |

Die Paarurteile sind frische direkte Quellen-/Rubrikvergleiche nach dem globalen Einzelurteils-Freeze. Sie wurden nicht aus Punktzahlen berechnet und sind keine zusätzlichen unabhängigen Modellwiederholungen. Bei kurzen Quellentexten gewinnt Flint beispielsweise 3:1 gegen Ornith, obwohl dessen altes Rubrikmittel deutlich höher liegt. Die Begründungen gewichten dort konkrete Bezugsgruppen, Einschränkungen und Quellenfehler stärker als die geschlossenere Argumentation des Gegenstücks. Unterschiedliche Bewertungsform und die neue Prüfsitzung sind zusätzliche Unsicherheit; alte Punkte und neue Präferenzen werden offen nebeneinander ausgewiesen und nicht nachträglich passend gemacht.

## Coding nach Ablauf

| Profil | direct-coding | mini-coding | mirror | pi-coding | vibe |
|---|---|---|---|---|---|
| Flint 1.1 | 0/6 | 2/6 | 6/6 | 6/6 | 6/6 |
| Gemma 4 | 4/6 | 1/6 | 4/6 | 4/6 | 4/6 |
| Inkling max | 6/6 | 6/6 | 5/6 | 6/6 | 6/6 |
| Nemotron Bolt | 1/6 | 5/6 | 3/6 | 4/6 | 5/6 |
| Nemotron Lightning | 0/6 | 2/6 | 4/6 | 3/6 | 4/6 |
| Ornith 1.5 | 0/6 | 4/6 | 4/6 | 5/6 | 6/6 |
| Qwen 3.8 xhigh | 6/6 | 5/6 | 6/6 | 5/6 | 5/6 |

Coding umfasst drei Aufgaben × zwei Wiederholungen je Ablauf. **Flint: Pi 6/6, Mirror 6/6, Vibe 6/6.** Damit ist es für diese kleinen Codingfälle ein ernstzunehmender Partner dieser Harnesses. Die 18 Versuche sind verschiedene Fälle/Seeds/Abläufe, keine 18 unabhängigen Wiederholungen derselben Bedingung.

Direkt 0/6 bedeutet keine gemessene algorithmische Null: drei Versuche scheitern als Infrastruktur-/Transportfall; die drei regulär beendeten direkten Fassungen liefern leeren beziehungsweise ungültigen Dateitransport. Mini erreicht 2/6: zwei reguläre Erfolge, ein 60-Minuten-Timeout, ein nativer XML-Fehler und zwei als `task_limit` gespeicherte lokale XML-Protokollfehler. Die letzten beiden sind **keine nachgewiesenen Token- oder Zeitlimits**. Die nativen CLI-Ergebnisse zeigen, dass der Ablauf hier ein wesentlicher Teil der praktisch gelieferten Fähigkeit ist. Aus dieser kleinen, nicht isoliert randomisierten Studie folgt keine allgemeine kausale Harness-Rangliste.

## Werkzeugaufgaben je Familie

| Familie | Profil | Geplant | Regulär beendet | Deterministischer Pass | Inhaltliche Quellenprüfung bestanden | Vollständig akzeptiert |
|---|---|---|---|---|---|---|
| Coding | Flint 1.1 | 30 | 23 | 20 | Artefakttests 20/26 | 20/30 |
| Coding | Gemma 4 | 30 | 27 | 17 | Artefakttests 17/27 | 17/30 |
| Coding | Inkling max | 30 | 29 | 29 | Artefakttests 29/29 | 29/30 |
| Coding | Nemotron Bolt | 30 | 24 | 18 | Artefakttests 19/27 | 18/30 |
| Coding | Nemotron Lightning | 30 | 29 | 13 | Artefakttests 13/30 | 13/30 |
| Coding | Ornith 1.5 | 30 | 29 | 19 | Artefakttests 19/30 | 19/30 |
| Coding | Qwen 3.8 xhigh | 30 | 29 | 27 | Artefakttests 27/29 | 27/30 |
| Loganalyse | Flint 1.1 | 12 | 12 | 3 | 8/9 | 3/12 |
| Loganalyse | Gemma 4 | 12 | 12 | 0 | 12/12 | 0/12 |
| Loganalyse | Inkling max | 12 | 12 | 7 | 10/12 | 6/12 |
| Loganalyse | Nemotron Bolt | 12 | 11 | 1 | 7/11 | 1/12 |
| Loganalyse | Nemotron Lightning | 12 | 12 | 0 | 9/9 | 0/12 |
| Loganalyse | Ornith 1.5 | 12 | 12 | 1 | 12/12 | 1/12 |
| Loganalyse | Qwen 3.8 xhigh | 12 | 12 | 5 | 12/12 | 5/12 |
| Dokumententscheidungen | Flint 1.1 | 10 | 8 | 4 | 8/8 | 4/10 |
| Dokumententscheidungen | Gemma 4 | 10 | 8 | 0 | 8/8 | 0/10 |
| Dokumententscheidungen | Inkling max | 10 | 9 | 5 | 8/9 | 5/10 |
| Dokumententscheidungen | Nemotron Bolt | 10 | 10 | 2 | 10/10 | 2/10 |
| Dokumententscheidungen | Nemotron Lightning | 10 | 8 | 0 | 6/7 | 0/10 |
| Dokumententscheidungen | Ornith 1.5 | 10 | 10 | 2 | 8/10 | 2/10 |
| Dokumententscheidungen | Qwen 3.8 xhigh | 10 | 10 | 5 | 9/9 | 5/10 |

Vollständig akzeptiert verlangt den bestehenden vollständigen Lauf-/Abschluss-/Artefaktvertrag und saubere Ressourcen; bei Logs/Dokumenten zusätzlich den inhaltlichen Quellenpass. Artefakttests und regulärer Lifecycle-Abschluss bleiben getrennte Befunde. Die Quellenpass-Nenner enthalten nur inhaltlich prüfbare Berichte, nicht alle geplanten Versuche.

## Loganalyse nach Ablauf

| Profil | mini-log | pi-log |
|---|---|---|
| Flint 1.1 | 0/6 | 3/6 |
| Gemma 4 | 0/6 | 0/6 |
| Inkling max | 3/6 | 3/6 |
| Nemotron Bolt | 1/6 | 0/6 |
| Nemotron Lightning | 0/6 | 0/6 |
| Ornith 1.5 | 0/6 | 1/6 |
| Qwen 3.8 xhigh | 3/6 | 2/6 |

## Dokumententscheidungen nach Ablauf

| Profil | canonical-rollout | mini-rollout | mini-supplier | pi-rollout | pi-supplier |
|---|---|---|---|---|---|
| Flint 1.1 | 1/2 | 1/2 | 0/2 | 2/2 | 0/2 |
| Gemma 4 | 0/2 | 0/2 | 0/2 | 0/2 | 0/2 |
| Inkling max | 2/2 | 1/2 | 0/2 | 2/2 | 0/2 |
| Nemotron Bolt | 1/2 | 0/2 | 0/2 | 1/2 | 0/2 |
| Nemotron Lightning | 0/2 | 0/2 | 0/2 | 0/2 | 0/2 |
| Ornith 1.5 | 1/2 | 0/2 | 0/2 | 1/2 | 0/2 |
| Qwen 3.8 xhigh | 2/2 | 2/2 | 0/2 | 1/2 | 0/2 |

## Quellenbindung und strenger Berichtvertrag

**Flint:** 20 regulär gelieferte, parsebare strukturierte Ausgaben, davon drei bloße Probe-/Leerberichte ohne positiven Quellenpass. 17 enthalten tatsächliche Prosa; 16 bestehen die Quellenprüfung. Acht Dokumentberichte wählen den wesentlichen fachlichen Entscheidungskern korrekt, aber nur vier erfüllen zusätzlich den vollständigen Berichtvertrag. Zwei Supplier-Versuche liefern keinen regulären Abschlussbericht; die beiden gelieferten Supplier-Berichte sind quellentreu, verfehlen aber weiterhin Vertragsanforderungen. Ein Quellenpass allein belegt weder Vollständigkeit noch Verwendbarkeit.

Bei Logs erreicht Flint mit Pi 3/6, mit Mini 0/6. Die drei Probe-/Leerberichte stammen aus Mini. Der einzige wesentliche neue Quellenbefund betrifft eine kategorische Behauptung über ausgebliebene Alarmierung, die die vorgelegten Logs nicht belegen. Eine zweite Gegenprüfung bestätigt das fehlende Fundament; die Einstufung als wesentlich ist ein dokumentierter Grenzfall mit mittlerer Schweregradsicherheit. Der betroffene Bericht scheitert ohnehin am vorgeschriebenen Unsicherheitscheck. Eine Einstufung als kleinerer Befund würde daher **Flints 3/12 vollständig akzeptierte Logversuche nicht ändern**.

**Gesamtkollektiv:** 154 geplante Log-/Dokumentpositionen; 144 parsebare Ausgaben, davon 138 substanzielle Berichte, 6 N/A und 10 weitere Positionen ohne prüfbaren Bericht. 127/138 bestehen den Quellencheck; elf haben einen wesentlichen Befund. Diese Quote ist keine Erfolgsquote über alle 154 geplanten Versuche.

Die [bestätigte historische Auth-Gegenbelegkorrektur](agentic/checkout-auth-evidence-audit-v0.1.md) bleibt separat sichtbar: Für die damaligen 72 Logpositionen steigt die Vollakzeptanz unter der ergänzten Regel von 13 auf 14, Inkling von 6/12 auf 7/12. Die Primärtabellen behalten den eingefrorenen Originalvertrag. Die Ergänzung wurde hier nicht auf Flint nachgerechnet und nicht stillschweigend mit der Originalbedingung vermischt.

## Zuverlässigkeit und Laufzeit

Flint: 77/86 reguläre Abschlüsse, fünf Infrastruktur-/Transportfehler, zwei lokale XML-Protokollfehler und zwei vollständige 60-Minuten-Timeouts. Alle 86 Positionen haben sauberen dokumentierten Postflight. Sämtliche acht Ausführungsepochen und Positionen wurden verifiziert; 1015 native Anfragekontrollen und 6992 normale Speicherdruckproben sind dokumentiert. 1006 abgeschlossene Gateway-Anfragen besitzen bekannte Tokenwerte. Verbräuche unvollständiger Anfragen bleiben unbekannt.

Im Gesamtkollektiv enden 574/602 Positionen regulär. Alle 602 haben sauberen Postflight. 177/364 geplante Coding-/Log-/Dokumentversuche sind unter den unveränderten Primärverträgen vollständig akzeptiert; diese heterogene Summe dient der Abdeckungsprüfung, nicht als universeller Modellscore.

## Laufzeiten

Minuten je vollständigem Versuch, Median regulärer Lifecycle-Abschlüsse einschließlich inhaltlicher Fehlschläge. Kein Erfolgsmedian; Abbrüche ausgeschlossen.

| Profil | Zusammenfassungen | Wissensfragen | Quellengebundene Kurztexte | Praktische Texte (Kalibrierung) | Coding | Loganalyse | Dokumententscheidungen |
|---|---|---|---|---|---|---|---|
| Flint 1.1 | 1,6 (n=6) | 2,4 (n=20) | 3,1 (n=4) | 3,8 (n=4) | 7,3 (n=23) | 9,3 (n=12) | 5,2 (n=8) |
| Gemma 4 | 2,3 (n=6) | 1,0 (n=20) | 1,4 (n=4) | 1,4 (n=4) | 4,6 (n=27) | 3,9 (n=12) | 3,2 (n=8) |
| Inkling max | 2,4 (n=6) | 1,5 (n=20) | 4,5 (n=4) | 7,5 (n=4) | 6,7 (n=29) | 5,3 (n=12) | 3,3 (n=9) |
| Nemotron Bolt | 6,2 (n=6) | 4,1 (n=20) | 17,6 (n=4) | 11,5 (n=4) | 13,4 (n=24) | 17,8 (n=11) | 8,5 (n=10) |
| Nemotron Lightning | 0,7 (n=6) | 0,7 (n=20) | 1,9 (n=4) | 1,1 (n=4) | 3,6 (n=29) | 5,4 (n=12) | 2,3 (n=8) |
| Ornith 1.5 | 1,0 (n=6) | 0,5 (n=20) | 3,2 (n=4) | 1,7 (n=4) | 3,9 (n=29) | 4,6 (n=12) | 1,6 (n=10) |
| Qwen 3.8 xhigh | 4,5 (n=6) | 2,5 (n=20) | 6,1 (n=4) | 6,9 (n=4) | 5,0 (n=29) | 3,4 (n=12) | 2,4 (n=10) |

Diese Mediane enthalten inhaltliche Fehlschläge und zählen weder fehlende Antworten als schnelle Erfolge noch Ausfälle als erfundene Inhaltsnullen. Flints akzeptierte Coding-Ergebnisse besitzen einen eigenen Nenner 20, seine regulären Coding-Abschlüsse 23. Modellladen, Denken, Werkzeuge und Verifikation sind Teil des dokumentierten Versuchs; Gates, spätere Entladung und Eigentümerpausen werden getrennt geführt. Herkunft, Modellreihenfolge, Kontext und Ladezustand sind nicht vollständig frisch randomisiert. Keine allgemeine kausale Geschwindigkeitsrangliste.

## Auswertungsverfahren und Grenzen

Die historischen 516 Positionen enthalten die zuvor fest geplanten 25 Nachholversuche für äußere Unterbrechungen; sie vergrößern den logischen Nenner nicht. Frühere Rohversuche bleiben erhalten.

Die [ursprünglichen Kriterien](../docs/comprehensive-evaluation-v0.1.md) bleiben unverändert. Neu 34 Einzelurteile global eingefroren, anschließend 204 direkte Paarvergleiche; zusätzlich 20 Quellenpositionen vor analytischer Zuordnung eingefroren. Zusammen mit den historischen 204 Einzelurteilen und 510 Paaren umfasst die Auswertung **238 Einzelurteile und 714 Paarvergleiche**. Alte Rohantworten, Urteile, Referenzen, Verifier und Lieferartefakte bleiben byteidentisch. Es gab keinen weiteren lokalen Modelllauf für diese Auswertung.

Der Eigentümer hatte parallele Codex-Prüfer ausdrücklich autorisiert. Drei weitere Prüfer neben dem Operator: ein zuständiger Prüfer je neuem Textfall, keine Vierfachbewertung jeder Antwort. Historische Einzel- und Paarurteile werden wiederverwendet; die neue Paarphase beurteilt die alten Gegenstücke direkt, ohne historische Zahlen zu öffnen. Prüferübereinstimmung wurde nicht gemessen; die genaue Judge-Modellversion ist nicht verfügbar.

Die Textansichten verdeckten Modell, Seed, Laufzeit, Herkunft und Thinking. Der Operator kennt die Projekthistorie. Der Schreibprüfer sah beim Folgen eines Rubrikverweises anonyme historische Präferenzbeispiele, keine Modellzuordnung oder alten Zahlen; laut Offenlegung nicht zur Wertung benutzt. Vollständige unabhängige Verblindung wird nicht behauptet. Rechnerische Kontrollen prüfen Abdeckung, Hashes, Rechenregeln, wörtliche Belege, Paarzuordnung und öffentliche Datenprojektion. Eine zusätzliche Gegenprüfung rechnet 474 Aggregatgruppen unabhängig nach; kein Mittel-/Nennerfehler festgestellt.

Flint: `flint-1.1:40b-a2b-nvfp4`, Ollama 0.40.17, Thinking explizit an, 262.144 Kontext je Anfrage, Temperatur 1,0/top_p 0,95/top_k 20, native Thinking-Wiederaufnahme bei Mini. Die vollständigen Profile einschließlich Digests, Sampling und Parser/Renderer stehen im JSON. Kein Token-Gesamtlimit, 60 Minuten Sicherheitsgrenze je vollständigem Versuch; Mirror behält 600 Sekunden je nativer Anfrage. Die 86 Flint-Versuche wurden nach ihrem Abschluss nicht wiederholt; sämtliche Fehler bleiben erhalten.

Alle 25 Fälle sind bekannte Entwicklungsfälle, davon zwei praktische Kalibrierungen; 43 anwendbare Fall-/Ablauf-Kombinationen × zwei Seeds je Profil. Zwei Wiederholungen sind keine geschätzten allgemeinen Erfolgswahrscheinlichkeiten und tragen keine Signifikanzbehauptung. Insbesondere fehlen neue große Codingprojekte, echte Langkontextaufgaben und ein einheitlicher autonomer Recherche-/Schreibworkflow. Ripple und die vorgemerkte Compaction-Aufgabe wurden nicht gestartet.

## Nachweisstand

| Neuer Freeze | Umfang | SHA-256 |
|---|---|---|
| scalar | 34 neue Einzelurteile | `504ca6295f21597def41dcefec37710fbaa231454507a74bffdfe783ace366d1` |
| pairwise | 204 neue Paare | `5edd5cb201655c4de7082ab155a72c7124e591ded5fca27b21b0bd7a35aa4bb1` |
| source | 20 neue Quellenpositionen | `8a49876d5875ba66fad634cd3e8d5b706049770cf0faa2925ffdb683bd66abee` |

Die begleitende JSON-Datei enthält die ungerundeten Familien-, Ablauf- und Fallwerte samt Nennern. Private Rohantworten, Quellenkopien, Kandidatenzuordnungen und detaillierte Prüfbelege bleiben lokal. Die [bisherige Sechs-Modell-Auswertung](comprehensive-comparison-assessment-v0.1.md) und ihre enge Auth-Diagnose bleiben als getrennte historische Stände erhalten.
