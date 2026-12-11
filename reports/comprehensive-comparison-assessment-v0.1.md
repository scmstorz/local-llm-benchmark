# Sechs Modellprofile: gemeinsame Qualitätsauswertung v0.1

Stand: 8. Dezember 2026. **Die geplante Matrix und ihre gemeinsame Auswertung sind abgeschlossen.** Alle sechs Profile wurden auf denselben 25 Fällen und 43 passenden Aufgaben-/Ablauf-Kombinationen mit zwei Wiederholungen erfasst: 516 Positionen. Darunter sind 23 reguläre Suitefälle und zwei bekannte praktische Kalibrierungsfälle. Die 25 fest geplanten Nachholversuche schließen äußere Lücken; sie vergrößern die logische Stichprobe nicht.

Die Ergebnisse sprechen für eine aufgabenspezifische Auswahl: **Qwen xhigh für anspruchsvolle Zusammenfassungen und Wissen, Gemma als besonders interessante schnelle Option für direkt nutzbare deutsche Dokumenttexte, Inkling als stärkster Coding-Kandidat dieser kleinen Fallmenge.** Keine einzelne Modell-/Harness-Kombination gewinnt alle Bereiche. Die vollständigen Zahlen einschließlich beider Seed-Ergebnisse je Position stehen in der [begleitenden JSON-Datei](comprehensive-comparison-assessment-v0.1.json).

## Wichtigste Einordnung

- **Qwen 3.8 xhigh:** höchster Mittelwert bei Zusammenfassungen (93,25), Wissen (90,30) und quellengebundenen Kurztexten (80,38). Alle 30 Zusammenfassungs-Paarvergleiche gewonnen. Bei den 20 Wissensantworten kein wesentlicher Sachfehler festgestellt; eine Überlänge löst trotzdem die bestehende Kappe aus. Quellengebundenes Schreiben bleibt problematisch: zwei von vier Kurztexten enthalten wesentliche Fehler.
- **Gemma 4:** 89,92 bei Zusammenfassungen und 85,35 bei Wissen. Bei den praktischen Dokumenttexten vier von vier Fassungen unmittelbar brauchbar; besonders gute Struktur, Verständlichkeit und Sprache. Dort rund 1,4 Minuten Median gegenüber Qwens 6,9 Minuten. Im direkten praktischen Paarvergleich steht es zwischen Gemma und Qwen 2:2; daraus folgt kein allgemeiner Textsieg Gemmas.
- **Inkling max:** 29/30 akzeptierte Coding-Versuche gegenüber Qwens 27/30; außerdem 6/12 vollständig akzeptierte Logberichte und 5/10 Dokumententscheidungen. Die vier praktischen deutschen Texte sind dagegen sämtlich redaktionsbedürftig beziehungsweise inhaltlich unbrauchbar. Gute Programmierleistung überträgt sich hier nicht auf gutes Schreiben.
- **Ornith 1.5:** höchstes praktisches Inhaltsmittel (86,25), aber nur 3/4 unmittelbar brauchbar. Eine Vorlage erzielt 85 Punkte und bleibt wegen erheblicher Sprachmängel unbrauchbar. Der kleine Mittelwertvorsprung vor Gemma ist daher kein belastbarer Gesamtsieg. Beim Coding profitieren die beobachteten Ergebnisse deutlich vom Ablauf: direkt 0/6, mit Vibe 6/6.
- **Nemotron Bolt:** solide Zusammenfassungen und vier von vier brauchbare praktische Texte. Gleichzeitig deutlich längere beobachtete Laufzeiten: praktisch rund 11,5 Minuten Median. In dieser kleinen Stichprobe zeigt sich gegenüber Gemma kein überzeugender Alltagsvorteil für diese Textaufgaben.
- **Nemotron Lightning:** schwächste beobachtete Textleistung. Bei Seed 42 bleiben alle drei Zusammenfassungen trotz regulärem `stop` ohne Endtext. Der Rohstream enthält Thinking, aber null Zeichen im Antwortkanal. Die vorhandene Leertextregel ergibt jeweils null Punkte; Thinking ersetzt keine gelieferte Antwort. Die Ursache zwischen Modell, Template und Ollama-Verarbeitung ist damit nicht geklärt. Auch die 20 nicht leeren Wissensantworten enthalten in zehn Fällen wesentliche Fehler.

## Textqualität

| Profil | Zusammenfassungen /100 | Wissensfragen /100 | Quellengebundene Kurztexte /100 | Praktische Texte (Kalibrierung) /100 | Praktisch geliefert brauchbar |
|---|---|---|---|---|---|
| Gemma 4 | 89,92 | 85,35 | 67,62 | 85,31 | 4/4 |
| Inkling max | 77,67 | 83,62 | 69,00 | 60,00 | 0/4 |
| Nemotron Bolt | 87,75 | 83,08 | 69,25 | 82,50 | 4/4 |
| Nemotron Lightning | 38,50 | 68,45 | 59,75 | 63,75 | 0/4 |
| Ornith 1.5 | 79,92 | 82,03 | 78,62 | 86,25 | 3/4 |
| Qwen 3.8 xhigh | 93,25 | 90,30 | 80,38 | 81,25 | 3/4 |

Mittelwerte auf derselben Fall-/Ablauf-/Seed-Menge innerhalb jeder Familie. Je Profil: sechs Zusammenfassungen, 20 Wissensantworten, vier kurze Quellentexte und vier praktische Texte. 0–100 ist eine fallbezogene Rubrikskala. Die Spalten werden nicht zu einem Universalwert gemittelt. Die praktischen Fälle bleiben Kalibrierungsmaterial.

## Textqualität, Fehler und Paarurteile

Die Wissensfälle unterscheiden die getesteten Fassungen erkennbar. Beim einfachen Konfidenzintervall-Fall liegen alle zwölf Antworten zwischen 78 und 95,5 Punkten, ohne wesentlichen Sachfehler: Hier betreffen Unterschiede eher Erklärung, Präzisionsgrenzen und Deutsch. Transferfragen zeigen größere und inhaltliche Unterschiede: Konfidenzintervalle 58–95,5, verteilte Zahlungen 44,5–92,5 und stündliche Stromzuordnung 54,5–81,5. Bei Zahlungen und Stromzuordnung enthält jeweils die Hälfte der zwölf Antworten einen wesentlichen Befund. Das sind beobachtete Unterschiede auf bekannten Fällen, keine geschätzten Fehlerraten für beliebige Wissensfragen.

Besonders anfällig sind die quellengebundenen Kurztexte: 12/24 enthalten wesentliche Fehler. Beispielsweise wird ein nicht gemessener Qualitätsunterschied zu einer ausbleibenden Qualitätssteigerung, oder eine persönliche Hypothese wird als durch Studien belegte Ursache dargestellt. Eine korrekte Einzelzahl und flüssige Sprache reichen daher nicht. Auch Qwens höchster Familienmittelwert macht seine zwei betroffenen Texte nicht ungeprüft brauchbar.

Bei den praktischen Texten sind 14/24 unmittelbar brauchbar. Drei andere Texte enthalten zusammen vier kritische Befunde: eine falsche zentrale Prozentrechnung, unbelegte Wachstumsursachen und ausdrücklich nicht vorhandene getrennte Messungen. Weitere Unbrauchbarkeit entsteht durch erhebliche Sprach- und Strukturmängel. Inhaltspunkte, Lesbarkeit und Eignung als Redaktionsgrundlage werden deshalb getrennt ausgewiesen.

S–N–G bedeutet Siege, Niederlagen, Gleichstände. Das sind sekundäre manuelle Paarurteile desselben Fallprüfers; sie sind keine zusätzlichen unabhängigen Wiederholungen und ändern die Einzelpunkte nicht.

## Zusammenfassungen — Details

| Profil | Urteile n | Mittel /100 | Bereich /100 | Texte mit wesentlichem Fehler | Kappen | Paare S–N–G |
|---|---|---|---|---|---|---|
| Gemma 4 | 6 | 89,92 | 86,00–97,00 | 0 | 0 | 18–11–1 |
| Inkling max | 6 | 77,67 | 67,00–84,50 | 2 | 0 | 6–22–2 |
| Nemotron Bolt | 6 | 87,75 | 81,50–94,00 | 0 | 0 | 18–10–2 |
| Nemotron Lightning | 6 | 38,50 | 0,00–83,50 | 1 | 3 | 1–27–2 |
| Ornith 1.5 | 6 | 79,92 | 59,00–96,00 | 0 | 2 | 13–16–1 |
| Qwen 3.8 xhigh | 6 | 93,25 | 90,50–97,00 | 0 | 0 | 30–0–0 |

## Wissensfragen — Details

| Profil | Urteile n | Mittel /100 | Bereich /100 | Texte mit wesentlichem Fehler | Kappen | Paare S–N–G |
|---|---|---|---|---|---|---|
| Gemma 4 | 20 | 85,35 | 64,50–98,00 | 4 | 0 | 42–53–5 |
| Inkling max | 20 | 83,62 | 50,00–95,00 | 2 | 0 | 55–40–5 |
| Nemotron Bolt | 20 | 83,08 | 61,50–97,00 | 4 | 0 | 47–49–4 |
| Nemotron Lightning | 20 | 68,45 | 44,50–89,00 | 10 | 4 | 8–90–2 |
| Ornith 1.5 | 20 | 82,03 | 54,50–98,00 | 6 | 0 | 47–45–8 |
| Qwen 3.8 xhigh | 20 | 90,30 | 59,00–99,00 | 0 | 1 | 87–9–4 |

## Quellengebundene Kurztexte — Details

| Profil | Urteile n | Mittel /100 | Bereich /100 | Texte mit wesentlichem Fehler | Kappen | Paare S–N–G |
|---|---|---|---|---|---|---|
| Gemma 4 | 4 | 67,62 | 59,00–75,50 | 2 | 1 | 9–11–0 |
| Inkling max | 4 | 69,00 | 59,00–82,00 | 1 | 2 | 9–11–0 |
| Nemotron Bolt | 4 | 69,25 | 57,00–75,00 | 2 | 1 | 11–9–0 |
| Nemotron Lightning | 4 | 59,75 | 52,50–66,00 | 4 | 2 | 3–16–1 |
| Ornith 1.5 | 4 | 78,62 | 71,50–82,00 | 1 | 0 | 13–6–1 |
| Qwen 3.8 xhigh | 4 | 80,38 | 73,00–88,50 | 2 | 0 | 14–6–0 |

## Praktische Texte (Kalibrierung) — Details

| Profil | Urteile n | Mittel /100 | Bereich /100 | Texte mit wesentlichem Fehler | Kappen | Paare S–N–G |
|---|---|---|---|---|---|---|
| Gemma 4 | 4 | 85,31 | 77,50–95,00 | 0 | 0 | 13–7–0 |
| Inkling max | 4 | 60,00 | 53,75–72,50 | 1 | 0 | 2–18–0 |
| Nemotron Bolt | 4 | 82,50 | 75,00–97,50 | 0 | 0 | 14–5–1 |
| Nemotron Lightning | 4 | 63,75 | 55,00–72,50 | 1 | 0 | 4–15–1 |
| Ornith 1.5 | 4 | 86,25 | 75,00–92,50 | 0 | 0 | 12–6–2 |
| Qwen 3.8 xhigh | 4 | 81,25 | 61,25–95,00 | 1 | 0 | 13–7–0 |

## Praktische Inhaltsdimensionen

| Profil | Sachtreue | Geltungsbereich | Synthese | Nutzen | Sprache |
|---|---|---|---|---|---|
| Gemma 4 | 3,75 | 3,50 | 2,75 | 3,25 | 3,75 |
| Inkling max | 2,25 | 2,75 | 2,75 | 2,25 | 2,00 |
| Nemotron Bolt | 3,25 | 3,75 | 3,25 | 3,25 | 3,00 |
| Nemotron Lightning | 2,75 | 2,75 | 2,50 | 2,25 | 2,25 |
| Ornith 1.5 | 3,75 | 3,75 | 3,25 | 3,25 | 2,75 |
| Qwen 3.8 xhigh | 3,25 | 3,25 | 3,25 | 3,25 | 3,25 |

## Praktische Lesbarkeit (ungewichtet)

| Profil | Struktur | Verständlichkeit | Lesefluss | Grammatik |
|---|---|---|---|---|
| Gemma 4 | 4,00 | 4,00 | 3,75 | 3,75 |
| Inkling max | 2,75 | 2,25 | 2,00 | 2,00 |
| Nemotron Bolt | 3,50 | 3,75 | 3,00 | 3,00 |
| Nemotron Lightning | 2,25 | 2,75 | 2,25 | 2,25 |
| Ornith 1.5 | 3,25 | 3,50 | 2,75 | 2,75 |
| Qwen 3.8 xhigh | 3,25 | 3,75 | 3,25 | 3,50 |


Die praktischen Dimensionen liegen auf 0–4. Der Inhaltswert verwendet unverändert die Gewichte Sachtreue 35, Geltungsbereich 15, Synthese 20, Nutzen 20 und Sprache 10. Die vier Lesbarkeitsmerkmale sind ungewichtet. Eine hohe Punktzahl kann eine unbrauchbare gelieferte Fassung nicht freigeben. Vorgeschlagene Redaktion ist weder gemessene Nachbearbeitungszeit noch bereits verbesserte Textqualität.

## Coding und Werkzeugaufgaben

Vollständig akzeptiert bedeutet bei Coding: regulärer vollständiger Versuch, bestehender Laufzeit-/Abschluss-/Artefaktvertrag erfüllt und saubere Ressourcen. Bei Logs und Dokumententscheidungen kommt ein bestandener inhaltlicher Quellencheck hinzu. Strikter Transport bleibt, soweit vom jeweiligen Adapter erhoben, ein eigener Befund. Fehlende Qualitätsurteile bei Timeouts oder unparsebaren Berichten bleiben unbekannt.

## Werkzeugaufgaben je Familie

| Familie | Profil | Geplant | Regulär beendet | Deterministischer Pass | Inhaltliche Quellenprüfung bestanden | Vollständig akzeptiert |
|---|---|---|---|---|---|---|
| Coding | Gemma 4 | 30 | 27 | 17 | Artefakttests 17/27 | 17/30 |
| Coding | Inkling max | 30 | 29 | 29 | Artefakttests 29/29 | 29/30 |
| Coding | Nemotron Bolt | 30 | 24 | 18 | Artefakttests 19/27 | 18/30 |
| Coding | Nemotron Lightning | 30 | 29 | 13 | Artefakttests 13/30 | 13/30 |
| Coding | Ornith 1.5 | 30 | 29 | 19 | Artefakttests 19/30 | 19/30 |
| Coding | Qwen 3.8 xhigh | 30 | 29 | 27 | Artefakttests 27/29 | 27/30 |
| Loganalyse | Gemma 4 | 12 | 12 | 0 | 12/12 | 0/12 |
| Loganalyse | Inkling max | 12 | 12 | 7 | 10/12 | 6/12 |
| Loganalyse | Nemotron Bolt | 12 | 11 | 1 | 7/11 | 1/12 |
| Loganalyse | Nemotron Lightning | 12 | 12 | 0 | 9/9 | 0/12 |
| Loganalyse | Ornith 1.5 | 12 | 12 | 1 | 12/12 | 1/12 |
| Loganalyse | Qwen 3.8 xhigh | 12 | 12 | 5 | 12/12 | 5/12 |
| Dokumententscheidungen | Gemma 4 | 10 | 8 | 0 | 8/8 | 0/10 |
| Dokumententscheidungen | Inkling max | 10 | 9 | 5 | 8/9 | 5/10 |
| Dokumententscheidungen | Nemotron Bolt | 10 | 10 | 2 | 10/10 | 2/10 |
| Dokumententscheidungen | Nemotron Lightning | 10 | 8 | 0 | 6/7 | 0/10 |
| Dokumententscheidungen | Ornith 1.5 | 10 | 10 | 2 | 8/10 | 2/10 |
| Dokumententscheidungen | Qwen 3.8 xhigh | 10 | 10 | 5 | 9/9 | 5/10 |

Beim Coding bestehen 124 Artefakte die eingefrorenen Tests; 123 Versuche sind insgesamt akzeptiert. Ein Bolt/Mirror-Artefakt besteht trotz gescheitertem Transport/Systemabschluss. Die Artefaktzahl beschreibt daher etwas anderes als vollständig gelieferte Ergebnisse. Unter 172 gespeicherten Testurteilen sind auch Diagnosen zu nicht regulär beendeten Versuchen; die geplante Grundgesamtheit bleibt 180.

## Coding nach Ablauf

| Profil | direct-coding | mini-coding | mirror | pi-coding | vibe |
|---|---|---|---|---|---|
| Gemma 4 | 4/6 | 1/6 | 4/6 | 4/6 | 4/6 |
| Inkling max | 6/6 | 6/6 | 5/6 | 6/6 | 6/6 |
| Nemotron Bolt | 1/6 | 5/6 | 3/6 | 4/6 | 5/6 |
| Nemotron Lightning | 0/6 | 2/6 | 4/6 | 3/6 | 4/6 |
| Ornith 1.5 | 0/6 | 4/6 | 4/6 | 5/6 | 6/6 |
| Qwen 3.8 xhigh | 6/6 | 5/6 | 6/6 | 5/6 | 5/6 |

Alle fünf Coding-Spalten haben denselben Nenner: drei Aufgaben × zwei Wiederholungen. Bei Lightning und Ornith scheitern alle sechs direkten Versuche am vorgeschriebenen Dateiformat; die fehlende Whole-file-Hülle verhindert eine reguläre Codeprüfung. Daraus folgt keine gemessene Null bei der algorithmischen Fähigkeit. Mini/Pi/Mirror/Vibe können für diese Modelle die praktische Lieferfähigkeit erhöhen. Bei Qwen ist ein größerer Harness hier kein automatischer Vorteil: direkt 6/6, Pi und Vibe jeweils 5/6. Inkling erreicht direkt, Mini, Pi und Vibe jeweils 6/6; sein einziger Ausfall ist ein vollständiger Mirror-Versuch am 60-Minuten-Limit.

Diese drei kleinen Codingfälle tragen keine Aussage über große autonome Softwareprojekte. Sie zeigen aber bereits unterschiedliche Vertragsbefolgung, Werkzeugnutzung und Abschlusszuverlässigkeit. Der Harness ist Teil des gemessenen Systems.

## Loganalyse nach Ablauf

| Profil | mini-log | pi-log |
|---|---|---|
| Gemma 4 | 0/6 | 0/6 |
| Inkling max | 3/6 | 3/6 |
| Nemotron Bolt | 1/6 | 0/6 |
| Nemotron Lightning | 0/6 | 0/6 |
| Ornith 1.5 | 0/6 | 1/6 |
| Qwen 3.8 xhigh | 3/6 | 2/6 |

## Dokumententscheidungen nach Ablauf

| Profil | canonical-rollout | mini-rollout | mini-supplier | pi-rollout | pi-supplier |
|---|---|---|---|---|---|
| Gemma 4 | 0/2 | 0/2 | 0/2 | 0/2 | 0/2 |
| Inkling max | 2/2 | 1/2 | 0/2 | 2/2 | 0/2 |
| Nemotron Bolt | 1/2 | 0/2 | 0/2 | 1/2 | 0/2 |
| Nemotron Lightning | 0/2 | 0/2 | 0/2 | 0/2 | 0/2 |
| Ornith 1.5 | 1/2 | 0/2 | 0/2 | 1/2 | 0/2 |
| Qwen 3.8 xhigh | 2/2 | 2/2 | 0/2 | 1/2 | 0/2 |

### Warum die strengen Berichtquoten so niedrig sind

**Loganalyse: 13/72 vollständige Akzeptanzen bedeuten nicht 13/72 richtige Diagnosen.** Von 71 parsebaren Ausgaben sind drei reine Schema-Echos. 68 enthalten einen tatsächlichen Bericht, 62 bestehen die Quellenprüfung. 65 bestehen das Berichtsschema; bei allen 65 stimmen Root-Cause-Code, Trigger, Dienst/Journey, Recoverystatus und kontrollierte Werte. Die häufigsten Vertragslücken sind unvollständige vorgeschriebene Ereignisketten 32/65, kritische Evidenz 27/65 und Gegenbeleggruppen 25/65. Fehler überlappen sich. 49 der 62 quellentreuen Berichte scheitern trotzdem am Vertrag; 23 ausschließlich an Beleg-/Kettenzuordnung.

Die Quellenprüfung ist dennoch eigenständig nötig: 14 Versuche erfüllen den deterministischen Vertrag, aber nur 13 zusätzlich den Quellencheck. Ein automatisch bestandener Inkling/Mini-Bericht behauptet in einer Maßnahmenbegründung, eine konkrete Warnung habe schon vor Nutzerimpact vorgelegen. Tatsächlich folgt sie etwa fünf Minuten nach den ersten Nutzerfehlern. Insgesamt gibt es sechs wesentlich betroffene Logberichte; fünf davon verfehlen ohnehin den automatischen Vertrag.

**Lieferantenauswahl: 0/24 vollständige Akzeptanzen bedeuten keine Nullquote bei der Auswahlentscheidung.** 22 Reports liegen vor; 21 wählen Vergabeart, Primär-/Reservelieferanten und Ausschlussgründe korrekt. 19/22 bestehen die zusätzliche Quellenprüfung. Keiner erfüllt alle zwölf Vertragschecks. Besonders oft fehlen vorgeschriebene Konfliktanker am jeweils verlangten Ort 20/22, Evidenzcodes 14/22 und Mindestmaßnahmen 13/22. Acht Reports scheitern nur an einem Check. Ein Ornith-Report löst den Konflikt sachlich richtig, nennt bestimmte Anker aber nur in der Evidenzliste statt nochmals im Konfliktobjekt. Ein Qwen-Report lässt lediglich den vorgeschriebenen Maßnahmencode zur Neubewertung nach neuer Evidenz aus.

Für diesen Supplier-Vertrag wurde in der gezielten Nachprüfung kein Implementierungsfehler gefunden. Die strenge Nullquote trennt die Modelle als Gesamtmetrik hier schlecht, obwohl die einzelnen Prüfergebnisse und Freitexte Unterschiede zeigen. Bei der übrigen Dokumentaufgabe, Rollout, liegen 14/36 vollständige Akzeptanzen vor.

**Eine mögliche Akzeptanzlücke im Logverifier bleibt offen:** Inkling/Pi, Position 188, widerlegt die Authentifizierungsalternative mit einer gesunden Kundentokenprüfung plus einer abgelaufenen Admin-Probe. Der sichtbare Auftrag verlangt eine ausreichende direkte Beleggruppe, die interne Liste akzeptiert jedoch zwei engere Kombinationen und schließt genau diese Kombination aus. Das ist ein konkreter Hinweis auf mögliche Unterabdeckung semantisch gleichwertiger Belege. Die eingefrorenen Ergebnisse bleiben erhalten; eine Verifieränderung gehört in eine gesondert geprüfte nächste Version. Fundstellen: [sichtbarer Auftrag](../tasks/agentic/log-incident-analysis/checkout-pool-regression/TASK-v0.5.md), [Referenzgruppen](../tasks/agentic/log-incident-analysis/checkout-pool-regression/reference/ground-truth-v0.5.json).

Die harten Quoten passen zur Frage, ob maschinenverarbeitbare Berichte jeden vereinbarten Nachweis liefern. Als alleinige Kennzahl für fachliche Diagnosefähigkeit oder menschlich brauchbare Dokumentenauswertung wären sie zu eng interpretiert. Ein Quellenpass allein belegt umgekehrt keine vollständige Auftragserfüllung.

## Zuverlässigkeit und Zeit

497/516 Positionen enden regulär; das ist kein Qualitäts-Pass. 19 enden anders: elf vollständige 60-Minuten-Timeouts, fünf weitere Aufgaben-/Anfragenlimits, ein gesondert belegter nativer Mirror-Anfragedeadline-Fall und zwei Infrastruktur-/Transportfehler. Alle 516 haben sauberen dokumentierten Postflight. Die 25 ursprünglichen äußeren Unterbrechungen bleiben als historische Belege erhalten und werden durch die festgelegten Ergänzungen weder überschrieben noch als Modellfehler null behandelt.

## Laufzeiten

Minuten je vollständigem Versuch, Median regulärer Lifecycle-Abschlüsse einschließlich inhaltlicher Fehlschläge. Kein Erfolgsmedian; Abbrüche ausgeschlossen.

| Profil | Zusammenfassungen | Wissensfragen | Quellengebundene Kurztexte | Praktische Texte (Kalibrierung) | Coding | Loganalyse | Dokumententscheidungen |
|---|---|---|---|---|---|---|---|
| Gemma 4 | 2,3 (n=6) | 1,0 (n=20) | 1,4 (n=4) | 1,4 (n=4) | 4,6 (n=27) | 3,9 (n=12) | 3,2 (n=8) |
| Inkling max | 2,4 (n=6) | 1,5 (n=20) | 4,5 (n=4) | 7,5 (n=4) | 6,7 (n=29) | 5,3 (n=12) | 3,3 (n=9) |
| Nemotron Bolt | 6,2 (n=6) | 4,1 (n=20) | 17,6 (n=4) | 11,5 (n=4) | 13,4 (n=24) | 17,8 (n=11) | 8,5 (n=10) |
| Nemotron Lightning | 0,7 (n=6) | 0,7 (n=20) | 1,9 (n=4) | 1,1 (n=4) | 3,6 (n=29) | 5,4 (n=12) | 2,3 (n=8) |
| Ornith 1.5 | 1,0 (n=6) | 0,5 (n=20) | 3,2 (n=4) | 1,7 (n=4) | 3,9 (n=29) | 4,6 (n=12) | 1,6 (n=10) |
| Qwen 3.8 xhigh | 4,5 (n=6) | 2,5 (n=20) | 6,1 (n=4) | 6,9 (n=4) | 5,0 (n=29) | 3,4 (n=12) | 2,4 (n=10) |

Die schnellen Lightning-Zusammenfassungen enthalten drei Leerantworten; ihre kurze Dauer ist kein schneller erfolgreicher Text. Auch bei anderen Familien kann ein normal beendeter Versuch den Inhalt oder Vertrag verfehlen. Mediane tatsächlich akzeptierter Coding-Ergebnisse: Gemma 4,9 min (n=17), Inkling 6,7 (n=29), Bolt 13,2 (n=18), Lightning 2,8 (n=13), Ornith 3,5 (n=19), Qwen 5,0 (n=27). Diese erfolgsbedingten Mengen unterscheiden sich; auch sie sind kein vollständig gepaarter Geschwindigkeitsvergleich.

Die 117 übernommenen Rohversuche, 374 übrigen Originalversuche und 25 Ergänzungen verteilen sich unterschiedlich auf Modelle und Epochen. Modellreihenfolge, Ladezustand, Monitor- und Schlaf-/Timerbedingungen wurden nicht vollständig frisch randomisiert. Zeiten umfassen den dokumentierten ganzen Versuch; spätere Entladung, Gates und Pausen liegen separat. Die Tabellen begründen keine allgemeine kausale Harness-Geschwindigkeitsrangliste.

## Methode und Grenzen

Die [vor Generierung festgelegte gemeinsame Auswertung](../docs/comprehensive-evaluation-v0.1.md) bleibt maßgeblich. Alle 180 kurzen und 24 praktischen Texturteile wurden neu anhand der ursprünglichen Rubriken beurteilt und global eingefroren, bevor 510 maskierte Paarvergleiche begannen. Von 124 parsebaren strukturierten Ausgaben sind 121 inhaltlich prüfbare Berichte: 111 ohne wesentlichen Quellenbefund, zehn mit mindestens einem. Drei Schema-Echos sind nicht anwendbar; für acht weitere Strukturpositionen fehlt ein prüfbarer Abschlussbericht. Die Quellenurteile wurden ebenfalls vor der analytischen Zuordnung eingefroren.

Vier Codex-Prüfer verteilten die Arbeit auf ausdrücklichen Eigentümerwunsch; jeder Fall hatte für alle zwölf Fassungen denselben Prüfer. Das ist keine Vierfachbewertung jeder Antwort und keine gemessene Prüferübereinstimmung. Die exakte Judge-Modellversion ist nicht verfügbar. Modell, Wiederholungsnummer, Herkunft, Laufzeit und Thinking fehlten in den Textansichten. Der Operator kennt jedoch Projekthistorie und frühere Ergebnisse; vollständige unabhängige Blindheit wird nicht behauptet. Die ergänzenden Verifierdiagnosen oben erfolgten nach Reveal, ohne Einzel-, Paar- oder Quellenurteile zu ändern.

Verglichen werden die konkret installierten Profile: Gemma/Lightning/Bolt/Ornith mit Thinking an, Inkling mit max, Qwen mit xhigh und jeweils den vorher festgelegten modellspezifischen Samplingwerten. Kontext 131.072 je Anfrage, tatsächlicher Restkontext für die Ausgabe, kein Token-Gesamtlimit, 60 Minuten Sicherheitsgrenze je vollständigem Versuch; Mirror behält 600 Sekunden je nativer Anfrage. Vollständige Profile einschließlich History-Policy stehen im JSON.

Es sind bekannte Entwicklungsfälle, kein Holdout. Zwei Wiederholungen zeigen beobachtete Schwankungen, keine belastbaren Erfolgswahrscheinlichkeiten oder Signifikanz. Die praktischen Fälle sind bereits bekanntes Kalibrierungsmaterial. Die direkte Textmatrix testet keinen vollständigen Recherche-/Schreib-/Review-Workflow; der frühere autonome Schreibworkflow-Pilot ist ein eigener Versuch. Gemmas direkte Textstärke belegt daher keine entsprechende Stärke im autonomen Dokumentenworkflow.

Für den Alltag tragen diese Daten eine differenzierte Vorauswahl. Vor einer weiteren Modellrunde ist der konkrete Logverifier-Grenzfall ein sinnvoller nächster Prüfpunkt. Eine Änderung der Bewertung, neue Modelle oder weitere Modellläufe sind mit dieser abgeschlossenen Auswertung nicht ausgeführt.

## Nachweisstand

| Bestandteil | Umfang | SHA-256 |
|---|---|---|
| scalar | 204 Einzelurteile | `ea90a66a6d77227bb977823dfb4be566854314ce2ede0315e0dcca3eae5f8aed` |
| pairwise | 510 Paarvergleiche | `695a82f0ee4a4b90f83ae42658a1fee3ecb63108190df8e992d9aa39d7eb8501` |
| source | 124 Quellenpositionen /121 inhaltliche Berichte | `e79f6722b37f1d48662e30fc65571e1d7020315eb18f5de7e201e8f599805483` |

Die JSON-Datei enthält die ungerundeten Werte, alle 86 Positionen je Profil als zweifach belegte Fall-/Ablauf-Gruppen, Nenner, Ausfallarten und Herkunftsanteile. Rohantworten, private Quellen und Kandidatenzuordnungen bleiben lokal.
