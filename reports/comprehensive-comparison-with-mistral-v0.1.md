# Neun Modellprofile im Vergleich mit Mistral Small und Ministral Reasoning

13. Dezember 2026 · [Alle Ergebnisse mit beiden Wiederholungen als JSON](comprehensive-comparison-with-mistral-v0.1.json) · [Bewertungsregeln](../docs/comprehensive-evaluation-v0.1.md) · [Vorheriger Stand mit Flint](comprehensive-comparison-with-flint-v0.1.md)

**Für die eigene Wissens- und Dokumentarbeit bleibt Qwen 3.8 xhigh die erste Wahl zum Analysieren und Zusammenfassen. Für einen versandfertigen deutschen Text aus Dokumenten würde ich Gemma 4 wählen.** Von den zwei neuen Profilen ist Small für kurze Antworten meist die bessere Wahl. Ministral Reasoning löst mehr Coding-Aufgaben und macht in den prüfbaren Dokumentberichten seltener wesentliche Quellenfehler. Für keine der beiden Aufgaben würde ich eines der neuen Profile als Standard einsetzen.

## Was ich wofür nehmen würde

| Aufgabe | Empfehlung | Entscheidender Befund |
| --- | --- | --- |
| Schwierige Wissensfragen | Qwen 3.8 xhigh | 90,30 Punkte. In 20 Antworten wurde kein wesentlicher Sachfehler festgestellt. Gegen Small 19 Siege und ein Gleichstand, gegen Ministral 20 Siege. |
| Forschungsarbeiten verdichten | Qwen 3.8 xhigh, bei Zeitdruck Gemma 4 | Qwen gewinnt alle 48 direkten Vergleiche. Gemma erreicht 89,92 Punkte bei 139 Sekunden Median gegenüber rund 272 Sekunden für Qwen. |
| Aus Dokumenten einen deutschen Text schreiben | Gemma 4 | 4/4 Fassungen direkt brauchbar, ebenso bei Bolt. Gemma braucht im Median 83 Sekunden, Bolt 690 Sekunden. Ornith hat den höchsten Punkteschnitt, aber nur 3/4 direkt brauchbare Fassungen. |
| Kurzer argumentierender Beitrag mit Quellen | Qwen als Entwurf, Zahlen und Schlussfolgerungen nachprüfen | Bester Mittelwert, trotzdem in zwei von vier Beiträgen mindestens ein wesentlicher Fehler. Bei beiden Mistral-Profilen jeweils vier von vier. |
| Kleine Coding-Aufgaben | Inkling max oder Qwen 3.8 xhigh | 29/30 bzw. 27/30 vollständig akzeptiert. Flint mit Pi, Mirror und Vibe zusammen 18/18. |
| Strukturierte Vorfallberichte und Dokumententscheidungen | Inkling oder Qwen mit anschließender Prüfung | Selbst die höchsten Abnahmequoten sind nur 6/12 bei Logs und 5/10 bei Dokumenten. Für eine autonome Freigabe reicht das nicht. |

## Textqualität aller neun Profile

Die Zahlen sind Mittelwerte auf der jeweiligen 100-Punkte-Skala. Die Spaltenüberschrift nennt den Umfang je Modell. Die Darstellung rundet wie im vorherigen Bericht auf zwei Stellen. Bei den praktischen Texten zählt zusätzlich, ob die gelieferte Fassung sofort einsetzbar war. Die Wortzahl ist dort ein Richtwert.

| Profil | Wissen · 20 | Zusammenfassungen · 6 | Quellenposts · 4 | Praxistexte · 4 | Direkt brauchbar |
| --- | --- | --- | --- | --- | --- |
| Mistral Small 3.2 | 72,03 | 59,92 | 48,88 | 55,94 | 1/4 |
| Ministral 3 Reasoning | 58,05 | 59,75 | 45,62 | 49,38 | 0/4 |
| Qwen 3.8 xhigh | 90,30 | 93,25 | 80,38 | 81,25 | 3/4 |
| Gemma 4 | 85,35 | 89,92 | 67,62 | 85,31 | 4/4 |
| Inkling max | 83,62 | 77,67 | 69,00 | 60,00 | 0/4 |
| Nemotron Bolt | 83,08 | 87,75 | 69,25 | 82,50 | 4/4 |
| Ornith 1.5 | 82,03 | 79,92 | 78,62 | 86,25 | 3/4 |
| Flint 1.1 | 73,40 | 76,25 | 66,00 | 72,50 | 0/4 |
| Nemotron Lightning | 68,45 | 38,50 | 59,75 | 63,75 | 0/4 |

### Welche Unterschiede in den neuen Texten auffallen

Die Kürzel m001 bis m172 bezeichnen im JSON die Positionen mit dem Präfix `mistral-`. Alle folgenden Beispiele sind anhand der jeweiligen Aufgabenquellen oder Referenz geprüft. Die Befunde beziehen sich auf die abgegebenen Texte.

| Fall | Small 3.2 | Ministral 3 Reasoning |
| --- | --- | --- |
| Wissensfragen | 8/20 mit wesentlichem Fehler. In beiden Screening-Antworten ist der Wechsel der Bezugsgruppe verständlich erklärt, 83,50 und 81,50 Punkte (m015, m102). | 14/20 mit wesentlichem Fehler. In m101 stimmt die Bayes-Rechnung. Im Folgebeispiel macht eine zwei Jahre frühere Diagnose aus fünf Jahren bis zum unveränderten Tod aber drei. Richtig wären sieben. |
| Zusammenfassungen | 4/6 mit wesentlichem Fehler. m005 unterstellt Vergleichsmessungen für jede Aufgabe. Im METR-Paper wurden Zeiten für 21 HCAST-Aufgaben geschätzt. | 4/6 mit wesentlichem Fehler. m091 macht aus der Zahl menschlicher Vergleichsversuche eine Zahl unterschiedlicher Fachkräfte. |
| Quellenposts | 4/4 mit wesentlichem Fehler. In m027 wird aus einem Anteil von 17 % mit mindestens 5 % GenAI-Beitrag zum EBIT ein Anteil mit irgendeinem messbaren Effekt. | 4/4 mit wesentlichem Fehler. m115 verwechselt die erwartete Beschleunigung von 24 % mit der nachträglichen Einschätzung von 20 %. |
| Entscheidungsvorlage | m083 begründet die Ablehnung und wahrt die Betriebsbeschränkung. Die zweite Fassung m170 nennt 40 % Zeitersparnis, obwohl sich aus den Summen 35 % ergeben. | m084 gibt die Amortisationszeit mit rund 4,4 Jahren an. Die Unterlagen ergeben rund 5,5 Monate. In m169 fehlt unter anderem die genaue Eingrenzung der Pflichtkontrolle. |
| Bibliotheksartikel | Beide Fassungen (m085, m172) schreiben der längeren Öffnung zusätzliche Reichweite zu. Die Daten belegen diese Ursache nicht. | Beide Fassungen (m086, m171) behaupten ebenfalls eine Wirkung der Öffnungszeit. m086 benennt vorher sogar die Grenzen des Vergleichs. |

**Wie stark zählt Überlänge?** Bei Ministral liegen 19 von 20 Wissensantworten über 800 Wörtern. Die Obergrenze von 59 Punkten senkt 13 Ergebnisse tatsächlich. Die übrigen sechs lagen schon im Rohwert bei höchstens 59. Das Mittel geht von 64,03 auf 58,05 zurück. Der Rohwert enthält bereits die Rubrik für Kürze und ist deshalb keine Messung unter einem geänderten Auftrag. Small bleibt in allen 20 Antworten im Wortlimit und erreicht vor der Kappung für einen kritischen Fehler 72,10, danach 72,03 Punkte. Der Abstand bleibt auch vor Anwendung der Obergrenzen sichtbar.

**Wie gut lassen sich die praktischen Texte weiterverwenden?** Von acht neuen Fassungen ist nur m083 direkt brauchbar. Bei sechs Fassungen wurde eine wesentliche Verzerrung belegt. Bei m169 fehlen entscheidende Präzisierungen. Als Redaktionsgrundlage wurden sechs Fassungen bedingt brauchbar, eine gut und eine schwach eingestuft. Bei der sichtbaren Gliederung erreicht Small 3,75 von 4, Ministral 3,00. Der Lesefluss fällt mit 2,75 bzw. 2,00 schwächer aus. Die vier Lesbarkeitsmerkmale bleiben getrennt vom Punktwert. Eine Überarbeitung wurde weder durchgeführt noch zeitlich gemessen.

## Direkter Vergleich der Fassungen

Die Zahlen sind **Siege – Niederlagen – Gleichstände** aus Sicht des zuerst genannten Modells. Je Zeile wurden 34 Paare derselben Aufgabe, desselben Ablaufs und desselben Seeds beurteilt. Die Urteile berücksichtigen Unterschiede bei Sachtreue, Geltungsbereich und Verwendbarkeit. Sie wurden separat begründet und ändern die Einzelpunkte nicht.

| Vergleich | Wissen | Zusammenfassungen | Quellenposts | Praxistexte |
| --- | --- | --- | --- | --- |
| Small gegen Reasoning | 13–5–2 | 3–3–0 | 4–0–0 | 2–2–0 |
| Small gegen Qwen | 0–19–1 | 0–6–0 | 0–4–0 | 0–4–0 |
| Small gegen Gemma | 6–14–0 | 0–6–0 | 1–3–0 | 0–4–0 |
| Small gegen Inkling | 3–16–1 | 0–6–0 | 1–3–0 | 0–3–1 |
| Small gegen Bolt | 3–15–2 | 0–6–0 | 1–3–0 | 0–4–0 |
| Small gegen Ornith | 4–15–1 | 1–5–0 | 0–4–0 | 0–4–0 |
| Small gegen Flint | 7–11–2 | 1–5–0 | 0–4–0 | 0–4–0 |
| Small gegen Lightning | 10–9–1 | 5–1–0 | 1–3–0 | 0–4–0 |
| Reasoning gegen Qwen | 0–20–0 | 0–6–0 | 0–4–0 | 1–3–0 |
| Reasoning gegen Gemma | 2–18–0 | 2–4–0 | 0–3–1 | 0–4–0 |
| Reasoning gegen Inkling | 3–16–1 | 1–5–0 | 0–4–0 | 0–4–0 |
| Reasoning gegen Bolt | 1–18–1 | 0–6–0 | 0–4–0 | 0–4–0 |
| Reasoning gegen Ornith | 1–18–1 | 0–6–0 | 0–4–0 | 0–4–0 |
| Reasoning gegen Flint | 5–15–0 | 1–5–0 | 0–4–0 | 0–4–0 |
| Reasoning gegen Lightning | 7–13–0 | 4–2–0 | 0–4–0 | 0–3–1 |

„Reasoning“ bezeichnet hier immer Ministral 3 14B Reasoning. Bei den Zusammenfassungen teilen sich die beiden neuen Profile die sechs Vergleiche. Bei den Praxistexten steht es 2 zu 2, obwohl nur eine der acht Fassungen direkt brauchbar ist. Eine Präferenz zwischen zwei Entwürfen ist daher noch keine Freigabe.

### Ein Fall, in dem das Wortlimit die Rangfolge verändert

Bei der Anwendung von Konfidenzintervallen auf eine Entscheidung liegt Small mit 81,25 Punkten vor Qwen mit 77,25. Eine der beiden Qwen-Antworten überschreitet die Wortgrenze und erhält höchstens 59 Punkte. Vor der Kappung erreicht Qwen in diesem Fall im Mittel 90,25. In beiden direkten Vergleichen überzeugt Qwen stärker, weil es die Unsicherheit um die praktische Mindestwirkung besser mit der Entscheidung verbindet. Wer eine harte Platzvorgabe hat, kann hier mit gutem Grund anders wählen als jemand, der eine möglichst gründliche Einordnung braucht.

Die folgende Aufschlüsselung zeigt den Mittelwert beider Wiederholungen und in Klammern die Zahl der Antworten mit mindestens einem wesentlichen Sachfehler. Sie erlaubt auch einen Blick auf die schwächsten Aufgaben eines ansonsten starken Profils.

| Wissensaufgabe | Small | Ministral | Qwen | Gemma |
| --- | --- | --- | --- | --- |
| Antibiotikaresistenz | 86,75 (0/2) | 59,00 (2/2) | 93,50 (0/2) | 88,25 (0/2) |
| Konfidenzintervalle erklären | 74,50 (0/2) | 59,00 (2/2) | 92,50 (0/2) | 88,75 (0/2) |
| Konfidenzintervalle anwenden | 81,25 (0/2) | 59,00 (0/2) | 77,25 (0/2) | 77,50 (1/2) |
| Verteilte Zahlungen | 52,50 (2/2) | 49,75 (2/2) | 88,75 (0/2) | 84,50 (0/2) |
| Zinsen und Inflation | 59,50 (2/2) | 57,25 (1/2) | 91,75 (0/2) | 87,25 (0/2) |
| Screening und Bayes | 82,50 (0/2) | 59,00 (2/2) | 94,50 (0/2) | 89,50 (0/2) |
| ML-Validierung und Datenleckage | 68,75 (1/2) | 58,25 (1/2) | 95,00 (0/2) | 94,75 (0/2) |
| mRNA-Wirkprinzip | 68,25 (2/2) | 65,00 (2/2) | 97,50 (0/2) | 94,00 (0/2) |
| Quellenbindung bei RAG | 79,25 (0/2) | 59,00 (0/2) | 97,00 (0/2) | 82,00 (1/2) |
| Erneuerbarer Strom und Bedarf | 67,00 (1/2) | 55,25 (2/2) | 75,25 (0/2) | 67,00 (2/2) |

## Coding nach Ablauf

Jede Spalte mit einem Ablauf hat sechs Versuche aus drei Aufgaben und zwei Wiederholungen. Für die Abnahme zählen der vorgegebene Lieferweg, die Tests und der saubere Abschluss.

| Profil | Direkt | Mini | Pi | Mirror | Vibe | Insgesamt |
| --- | --- | --- | --- | --- | --- | --- |
| Mistral Small 3.2 | 0/6 | 0/6 | 0/6 | 0/6 | 0/6 | 0/30 |
| Ministral 3 Reasoning | 0/6 | 2/6 | 2/6 | 2/6 | 1/6 | 7/30 |
| Qwen 3.8 xhigh | 6/6 | 5/6 | 5/6 | 6/6 | 5/6 | 27/30 |
| Gemma 4 | 4/6 | 1/6 | 4/6 | 4/6 | 4/6 | 17/30 |
| Inkling max | 6/6 | 6/6 | 6/6 | 5/6 | 6/6 | 29/30 |
| Nemotron Bolt | 1/6 | 5/6 | 4/6 | 3/6 | 5/6 | 18/30 |
| Ornith 1.5 | 0/6 | 4/6 | 5/6 | 4/6 | 6/6 | 19/30 |
| Flint 1.1 | 0/6 | 2/6 | 6/6 | 6/6 | 6/6 | 20/30 |
| Nemotron Lightning | 0/6 | 2/6 | 3/6 | 4/6 | 4/6 | 13/30 |

**Warum Small bei 0/30 liegt.** Sechsmal kam über den direkten Weg kein gültiges Dateipaket an. 19 weitere Versuche scheiterten an öffentlichen Tests, vier an verdeckten Tests und einer am Zeitlimit. Bei m033 etwa blieb die Verarbeitung nach einer leeren Seite stehen, obwohl eine Folgeseite vorhanden war. Ein größeres Zeitbudget allein hätte die 29 regulär beendeten Versuche nicht repariert.

**Wo Ministral punktet.** Drei Erfolge betreffen die Seitennavigation, vier die PHP-Migration. Beim asynchronen Cache bleibt es wie bei Small bei 0/10. Von 27 regulären Abschlüssen sind sieben akzeptiert, fünf haben ein fehlerhaftes Dateipaket, acht scheitern an öffentlichen und sieben an verdeckten Tests. Dazu kommen zwei Zeitüberschreitungen und ein Infrastrukturfehler. Die Daten liefern keinen Hinweis auf einen besonderen Vorteil von Vibe mit diesen beiden Modellen.

## Quellenbindung und vollständige Berichte

Bei der Quellenprüfung zählen wesentliche Falschaussagen oder unbelegte Behauptungen im gelieferten Bericht. Ein Ergebnis kann diese Prüfung bestehen und dennoch geforderte Belege, präzise Ursachenketten oder konkrete Maßnahmen auslassen. Für die vollständige Abnahme sind zusätzlich alle automatischen Prüfungen und ein sauberer Abschluss erforderlich. Die Spalten „quellentreu“ beziehen sich nur auf beurteilbare Berichte. Die Abnahme verwendet alle geplanten Versuche.

| Profil | Logs quellentreu | Logs abgenommen | Dokumente quellentreu | Dokumente abgenommen |
| --- | --- | --- | --- | --- |
| Mistral Small 3.2 | 11/11 | 0/12 | 3/6 | 0/10 |
| Ministral 3 Reasoning | 3/10 | 0/12 | 7/9 | 0/10 |
| Qwen 3.8 xhigh | 12/12 | 5/12 | 9/9 | 5/10 |
| Gemma 4 | 12/12 | 0/12 | 8/8 | 0/10 |
| Inkling max | 10/12 | 6/12 | 8/9 | 5/10 |
| Nemotron Bolt | 7/11 | 1/12 | 10/10 | 2/10 |
| Ornith 1.5 | 12/12 | 1/12 | 8/10 | 2/10 |
| Flint 1.1 | 8/9 | 3/12 | 8/8 | 4/10 |
| Nemotron Lightning | 9/9 | 0/12 | 6/7 | 0/10 |

**Logs.** Alle elf prüfbaren Berichte von Small bestehen die Quellenprüfung. In zehn beanstandet der automatische Prüfer die Ursachenkette und in zehn die kritischen Belege. Bei Ministral bestehen drei von zehn die Quellenprüfung. In m070 wird die Dauer einer einzelnen Anfrage von 2.012 Millisekunden zum 95. Perzentil erklärt. m072 nennt 913 offene Vorgänge, obwohl nach 301 Abschlüssen noch 612 offen sind.

**Dokumente.** Bei allen 15 gelieferten Berichten fehlen geforderte Evidenznachweise. Small empfiehlt in m079 einen Anbieter mit ausschließendem Befund und gibt in m162 eine Region mit 94 % bei geforderten 95 % frei. Ministral deutet in m082 einen offenen kritischen Befund als unbegründet. Der Lieferantenfall ist für die gesamte Suite auffällig. Bei 36 Versuchen über alle neun Profile liegen 29 prüfbare Berichte vor. 24 bestehen die Quellenprüfung, keiner erfüllt alle Anforderungen. Hier lohnt eine eigene Prüfung, welche Pflichtnachweise für die konkrete Nutzung entscheidend sind.

### Wo die neuen Berichte ankamen

| Ablauf | Small quellentreu | Ministral quellentreu | Small ohne Bericht | Ministral ohne Bericht |
| --- | --- | --- | --- | --- |
| Logs mit Mini | 6/6 | 2/6 | 0/6 | 0/6 |
| Logs mit Pi | 5/5 | 1/4 | 1/6 | 2/6 |
| Rollout mit vereinheitlichten Daten | 1/2 | 1/2 | 0/2 | 0/2 |
| Rollout mit Mini | 1/2 | 2/2 | 0/2 | 0/2 |
| Rollout mit Pi | – | 2/2 | 2/2 | 0/2 |
| Lieferanten mit Mini | 1/2 | 1/1 | 0/2 | 1/2 |
| Lieferanten mit Pi | – | 1/2 | 2/2 | 0/2 |

Insgesamt sind bei den neuen Profilen 24 der 36 prüfbaren Berichte ohne wesentlichen Quellenbefund, zwölf mit Befund. Alle 44 geplanten Berichtspositionen scheitern bereits an der automatischen Abnahme oder liefern kein abnahmefähiges Ergebnis. Bei m064, m068, m077, m080, m081, m154, m164 und m168 fehlt ein prüfbarer Abschlussbericht. Zwischenergebnisse in m081 und m168 ersetzen ihn nicht. Fehlende Berichte zählen als unbekannt bei der Quellenprüfung.

## Laufzeiten und Ausfälle

Median in Sekunden mit Anzahl regulär abgeschlossener Versuche in Klammern. Eingerechnet sind auch fachlich gescheiterte Abgaben. Abbrüche und Pausen gehen nicht in diese Mediane ein. Die JSON-Datei führt zusätzlich die Medianzeiten vollständig akzeptierter Werkzeugversuche mit eigenem Nenner.

| Profil | Wissen | Zusammenfassungen | Quellenposts | Praxistexte | Coding | Logs | Dokumente |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Mistral Small 3.2 | 67 (20) | 91 (6) | 67 (4) | 71 (4) | 89 (29) | 96 (11) | 123 (10) |
| Ministral 3 Reasoning | 144 (20) | 214 (6) | 172 (4) | 212 (4) | 361 (27) | 281 (12) | 265 (9) |
| Qwen 3.8 xhigh | 153 (20) | 272 (6) | 368 (4) | 413 (4) | 302 (29) | 207 (12) | 144 (10) |
| Gemma 4 | 60 (20) | 139 (6) | 85 (4) | 83 (4) | 275 (27) | 234 (12) | 195 (8) |
| Inkling max | 91 (20) | 142 (6) | 268 (4) | 447 (4) | 404 (29) | 318 (12) | 198 (9) |
| Nemotron Bolt | 244 (20) | 372 (6) | 1054 (4) | 690 (4) | 805 (24) | 1068 (11) | 509 (10) |
| Ornith 1.5 | 27 (20) | 63 (6) | 191 (4) | 100 (4) | 234 (29) | 274 (12) | 95 (10) |
| Flint 1.1 | 147 (20) | 97 (6) | 186 (4) | 230 (4) | 440 (23) | 559 (12) | 314 (8) |
| Nemotron Lightning | 44 (20) | 45 (6) | 111 (4) | 66 (4) | 214 (29) | 326 (12) | 136 (8) |

Von 172 neuen Positionen enden 166 regulär, davon 84 bei Small und 82 bei Ministral. Drei Versuche erreichten die 60-Minuten-Grenze (m049, m050, m141). Bei m049 kam zur nachgewiesenen Zeitüberschreitung eine vorläufige Fehlermeldung beim Aufräumen hinzu. Der Controller hielt aus diesem Grund an. Die Abschlussprüfung war sauber, der Versuch zählt einmal als Timeout. Bei m080 wies die Mini-Anbindung eine Markierung im bisherigen Denktext zurück, bei m143 lehnte Ollama den Rollenwechsel im Mirror-Verlauf ab. m154 wurde wegen Speicherdrucks abgebrochen. Diese sechs Positionen bleiben im Nenner der jeweiligen Aufgabe. Es wurde kein Ersatzversuch ausgewählt und kein Texturteil aus einem Abbruch abgeleitet.

## Umfang, Messbedingungen und Grenzen

- **Abdeckung.** Neun Profile durchliefen dieselben 25 bekannten Aufgaben mit jeweils 43 passenden Kombinationen aus Aufgabe und Ablauf und den Seeds 42 und 314159. Von 774 Positionen endeten 740 regulär. Die zwei praktischen Schreibaufgaben bleiben Kalibrierungsfälle. Getestet wurde direkte Textproduktion aus bereitgestellten Quellen. Ein autonomer Recherche- und Schreibworkflow war hier nicht Teil der Aufgabe.
- **Bewertung.** 68 neue Einzelurteile wurden vor den 510 neuen direkten Paarvergleichen festgeschrieben. Die sieben früheren Profile behalten ihre 602 Positionen und 714 Paarurteile unverändert. Damit liegen 306 Einzelurteile und 1.224 Paarurteile vor. Unter den insgesamt 198 Berichtspositionen sind 174 inhaltlich beurteilbar, davon 151 ohne wesentlichen Quellenbefund und 23 mit Befund. Bei sechs Berichten war die Prüfung nicht anwendbar, bei 18 Positionen bleibt das Urteil offen. Die 270 Coding-Positionen verwenden die vorhandenen Verifier.
- **Prüfer.** Codex-Prüfer teilten die Fälle auf. Die Bewertungsansichten verdeckten Modell, Seed, Zeit und Denktext. Die Zuordnung für die Auswertung wurde nach Sicherung der Einzel-, Quellen- und Paarurteile geöffnet. Die Projekthistorie war bekannt. Es gab keine unabhängige Mehrfachbewertung pro Text, keine neue menschliche Präferenzrunde und keine Messung der Prüferübereinstimmung. Die wiederholte Verwendung derselben Antwort in mehreren Paaren vergrößert die Zahl unabhängiger Antworten nicht.
- **Profilwahl.** Mistral Small 3.2 24B Instruct Q8 lief mit Temperatur 0,15, Ministral 3 14B Reasoning Q8 mit 1,0 und dem vorgesehenen Reasoning. Beide liefen mit Ollama 0.40.22, 131.072 Kontexttokens je Anfrage, top_p 0,9, top_k 40, min_p 0, Wiederholungsstrafe 1 und Präsenzstrafe 0. Kein Token-Gesamtlimit, 60 Minuten pro vollständigem Versuch, bei Mirror zusätzlich 600 Sekunden pro Anfrage. Pro Aufgabe und Ablauf startete beim ersten Seed Small zuerst, beim zweiten Ministral. Vibe war trotz eines unerwünschten Zeilenpräfixes im technischen Vorabtest zugelassen. Die strikten Fehlversuche bleiben dokumentiert und die Aufgabenregeln unverändert.
- **Vergleichsgrenzen.** Die früheren Profile liefen mit Ollama 0.40.17. Flint hatte 262.144 Kontexttokens, die anderen sechs 131.072. Auch die Behandlung vorheriger Denktexte bei Mini und die Überwachung unterscheiden sich zwischen Messrunden. Die Werte beschreiben die installierten Kombinationen. Aus zwei Wiederholungen lassen sich weder allgemeine Fehlerquoten noch der isolierte Effekt von Modell, Reasoning oder Harness ableiten. Es gibt keine über alle Familien verrechnete Gesamtnote.

## Nachweise

Die JSON-Datei enthält die ungerundeten Gruppenwerte und Ergebnisse pro Fall, Ablauf und Seed. Für die neun Profile wurden die Zahlen, Zeitnenner, Paarzuordnungen und Akzeptanzen gegen die Einzelpositionen geprüft. Rohantworten und detaillierte Prüfbelege bleiben lokal.

| Gesicherter Stand | SHA-256 |
| --- | --- |
| Messplan | `7919ead3edcd50b6df5968a447d665248206128b74ef39e8db7f630584d67028` |
| Einzelurteile | `ac5c0a020af867f4bafe9778821ca4bdb0750805687de0dfcea26d54360d59a2` |
| Quellenprüfung | `b804ddc06a1eafc520ac10ed388c40fec595deb7d33bdcdcc926a9761bfc3e07` |
| Paarurteile | `d160bb7228ce5210aaa42b0a2ae3b01611ae96c9dc44205a01c1e7283ea36f6f` |
| Ergebnisdaten | `e8197592ca2b9f22578d5c7c215c3c5a2ceca5ce3c54a367728e23048b5fb56a` |
