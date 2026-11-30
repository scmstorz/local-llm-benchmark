# Profilierter Basisvergleich: Auswertung v0.1

**Qwen 3.8 mit xhigh liefert in dieser Runde den stärksten Textvergleich. Inkling ist bei Wissen und Zusammenfassungen der schnellere Kandidat. Bolt bringt hier keinen allgemeinen Qualitätsgewinn.** Beim Coding zeigen sich vor allem Unterschiede bei Ausgabeformat, Tests und Zeitgrenzen. Log- und Dokumentberichte treffen meist die Kerndiagnose beziehungsweise Auswahl, erfüllen aber oft den vollständigen Beleg- und Ergebnisvertrag nicht.

Alle 123 Positionen sind abgeschlossen; es gab keine neuen Generierungen, Wiederholungen oder nachträglichen Reparaturen. Ausgewertet wurden die vorhandenen Testresultate, 44 direkte Textantworten und 29 lesbare Log-/Dokumentberichte. [Maschinenlesbare Auswertung](core-profile-comparison-assessment-v0.1.json) und [unveränderter Generierungsabschluss](core-profile-comparison-generation-v0.1.md).

## Direkte Texte: Qualität und Wartezeit

Zellen enthalten **Punkte von 100 / mediane Versuchsdauer in min:s**. Qualität nach den bestehenden, aufgabenspezifischen Rubriken. Wissen verwendet die neun Fälle mit Antworten aller drei Modelle; Qwens fehlender zehnter Fall wird nicht als null Punkte behandelt.

| Profil | Wissen, 9 gemeinsame Fälle | Zusammenfassungen, 3 Fälle | Schreiben, 2 Fälle |
| --- | ---: | ---: | ---: |
| Qwen 3.8 · xhigh | 84,3 / 2:31 | 91,3 / 4:37 | 79,0 / 6:08 |
| Inkling 2 Mini · max | 79,1 / 1:37 | 81,8 / 2:07 | 65,5 / 10:15 |
| Nemotron Bolt · Thinking | 79,6 / 4:00 | 83,7 / 5:21 | 62,5 / 8:21 |

- **Qwen:** stärkste Mittelwerte in allen drei Textfamilien; bei Zusammenfassungen auch auf jedem der drei Fälle vorn. Bei Wissen gewinnen andere Modelle einzelne Aufgaben. Ein Transfertext überschreitet mit 808 Wörtern das feste Maximum von 800 und erhält deshalb 59 Punkte. Der Mittelwert vor dieser finalen Deckelung beträgt auf denselben neun Fällen 87,0 statt 84,3.
- **Inkling:** bei Wissen und Zusammenfassungen deutlich kürzere Wartezeiten, ohne überall dieselbe inhaltliche Qualität zu erreichen. Der Impftext enthält etwa die unbelegte Aussage, ein Impfstoff könne Infektionen „wahrscheinlicher oder seltener“ machen. Der erste Schreibtext hat 609 statt maximal 600 Wörter; der zweite ist sehr zahlenlastig und benötigt rund 16 Minuten.
- **Bolt:** im Wissensvergleich etwa auf Inkling-Niveau, aber langsamer. Im METR-Summary werden mehr als 800 menschliche Versuche zu mehr als 800 Personen; im zweiten Schreibtext wird eine gemessene Verlangsamung von 19% in eine Zeitverkürzung umgedreht. Größeres Modell und längeres Denken verhindern solche Fehler nicht.

Die Schreibaufgaben sind kurze LinkedIn-Posts mit Quellenpaket, keine vollständigen Schreibworkflows. Alle drei Modelle lassen Befunde oder wichtige Grenzen aus; ein guter Score bedeutet keine ungeprüfte Publikationsfreigabe. Die in einem früheren separaten Dokumentenpilot beobachtete Gemma-Stärke wird hier weder bestätigt noch widerlegt: **Gemma ist kein Teilnehmer dieser Runde.**

## Coding: direkte Antwort und vier Harnesses

Zellen: **vollständig akzeptiert / auswertbare Versuche · Medianzeit regulär beendeter Versuche**. Vollständig bedeutet hier Tests plus regulär akzeptierter Ausführungsweg. Eigentümerpausen fehlen im Nenner; Zeit-/Transportfehler bleiben darin. Laufzeitmediane enthalten diese Fehler nicht, deshalb stehen sie separat darunter.

| Ablauf | Qwen xhigh | Inkling max | Bolt Thinking |
| --- | ---: | ---: | ---: |
| Direkte Antwort | 3/3 · 4:02 | 3/3 · 1:54 | 1/3 · 6:44 |
| Mini | 2/3 · 1:34 | 3/3 · 3:40 | 3/3 · 13:07 |
| Pi | 3/3 · 3:21 | 2/2 · 5:40 | 2/3 · 10:15 |
| Mirror CLI | 3/3 · 4:41 | 2/3 · 7:06 | 1/3 · 22:52 |
| Mistral Vibe | 3/3 · 7:03 | 3/3 · 15:33 | 2/2 · 13:22 |

Es sind drei unterschiedliche Coding-Aufgaben, jeweils nur ein Versuch pro Modell/Ablauf. Inkling/Pi und Bolt/Vibe haben wegen Eigentümerpausen nur zwei auswertbare Versuche. Sie sind deshalb kein vollständiger Drei-Fälle-Vergleich.

- Bolt liefert bei zwei direkten Antworten einen falschen Datei-Umschlag (`<<<FILE ...>` statt des verlangten vollständigen Markers). Der Verifier kann den Code nicht übernehmen; das ist **Formatversagen, kein gemessener Beweis falschen Codes**. Mini löst für Bolt alle drei Aufgaben korrekt.
- Qwen/Mini scheitert beim Async-Cache an einem echten versteckten Verhaltenstest: Nach synchron geworfenem Loader-Fehler muss ein neuer Versuch möglich sein. Sieben von acht versteckten Checks bestehen; der eingefrorene Gesamttest bleibt fehlgeschlagen.
- Mirror/Bolt/Pagination besteht die Codeprüfungen, scheitert jedoch am Ausführungs-/Transportweg nach nativen Request-Timeouts. Deshalb **2/3 korrekte geprüfte Artefakte, aber nur 1/3 vollständig akzeptierte Versuche** für Mirror/Bolt. Keine Umwertung des ursprünglichen Infrastrukturfehlers.
- Zwei ganze Coding-Versuche erreichen die 60-Minuten-Grenze: Bolt/Pi und Inkling/Mirror beim Async-Cache. Mirror/Bolt erreicht dort zusätzlich das eigene native Request-Limit von 600 Sekunden. Dieses innere Limit ist vom äußeren 60-Minuten-Watchdog zu unterscheiden.

Für diese kleinen, klar testbaren Coding-Fälle liefern Mirror und Vibe keinen durchgängigen Nutzen gegenüber direkter Antwort, Mini oder Pi. Vibe besteht zwar jeden regulär beendeten Versuch, braucht insbesondere mit Inkling deutlich länger. Das belegt keinen allgemeinen Nachteil großer Harnesses bei längeren, offeneren Projekten.

## Loganalyse: richtige Diagnose genügt noch nicht

Zellen: **bestehender automatischer Vertrag / auswertbare Versuche → zusätzlich mit Quellenprüfung akzeptiert**.

| Ablauf | Qwen | Inkling | Bolt |
| --- | ---: | ---: | ---: |
| Mini | 1/3 → 1/3 | 2/3 → 0/3 | 0/2 → 0/2 |
| Pi | 1/3 → 1/3 | 1/3 → 0/3 | 0/2 → 0/2 |

Alle 16 vorhandenen Berichte treffen die zentrale Ursachenkategorie. Nur fünf bestehen sämtliche bestehenden automatischen Kriterien, nur zwei zusätzlich die materielle Quellenprüfung: Qwen/Pi beim Retry-Queue-Fall und Qwen/Mini beim Clock-Skew-Fall. Häufig fehlen geforderte Ereignisse in Kausalkette oder Gegenbelegen, Pflichtmaßnahmen oder Unsicherheitscodes; einmal heißt das JSON-Feld `rationale` statt `reason`.

**Drei automatisch vollständig akzeptierte Inkling-Berichte fallen bei der Quellenprüfung durch.** Ein Bericht bezeichnet eine Sättigungswarnung um 08:22 als vor dem ersten Nutzerschaden um 08:17 liegend; ein anderer empfiehlt die Bearbeitung von angeblich noch 913 offenen Autorisierungen, obwohl final nur 612 offen sind; ein dritter behauptet ausgebliebene Alarmierung, über die das Log keine Auskunft gibt. Richtige Codes und vorhandene Event-IDs garantieren keine richtige Aussage.

## Dokumente: richtige Auswahl, lückenhafte Begründung

Für sämtliche 13 lesbaren Dokumentberichte sind die Kernentscheidungen richtig: **Rollout nur North; Lieferant Atlas, Reserve Boreal**, mit den richtigen entscheidenden Ausschlussgründen. Acht Rollout-Berichte bestehen die zusätzliche materielle Quellenprüfung; fünf davon erfüllen auch sämtliche eingefrorenen automatischen Kriterien. Beim Lieferantenfall erfüllt keiner den vollständigen Vertrag.

| Dokumentaufgabe / Ablauf | Qwen vollständig | Inkling vollständig | Bolt vollständig |
| --- | ---: | ---: | ---: |
| Rollout / kanonischer Text | 1/1 | 1/1 | 0/1 |
| Rollout / Mini | 1/1 | ressourcenbedingt zensiert | 0/1 |
| Rollout / Pi | 1/1 | 1/1 | 0/1 |
| Lieferant / Mini | 0/1 | 0/1 | 0/1 |
| Lieferant / Pi | 0/1 | 0/1 · Parserfehler | 0/1 |

„Kanonischer Text“ bedeutet bereits extrahierte, strukturierte Evidenz als Eingabe. Mini/Pi lesen die Originalformate DOCX, PDF und XLSX über Werkzeuge. Dies vergleicht ganze Arbeitswege; es isoliert nicht den Harness bei identischer Informationsdarstellung.

Beim Rollout fehlen Bolt Pflichtbelege beziehungsweise der passende Richtlinienanker am Dashboard-Konflikt. Bei Lieferanten fehlen unter anderem die finale Signatur-Notiz, verpflichtende Belege direkt am jeweiligen Konflikt oder eine ausdrückliche Neubewertungsmaßnahme. Ein Beleg an anderer Stelle des Reports erfüllt diese vorher sichtbare lokale Pflicht nicht automatisch. Zusätzliche gültige Anker sind im verwendeten Lieferanten-Verifier 2.1.0 erlaubt; der ältere Exact-Set-Fehler wurde hier nicht erneut angewandt.

Zwei Lieferantenberichte haben darüber hinaus materielle Freitextfehler: Qwen/Pi nennt den ausdrücklich **nicht unterzeichneten** Entwurf „unterzeichnet“. Qwen/Mini behauptet, das Dashboard dürfe Assurance- und Kapazitäts-Gates nicht berücksichtigen; die Richtlinie verbietet deren Überstimmung, nicht ihre Berücksichtigung. Bei Inkling/Pi endet der Lauf am Tool-JSON-Parser, es gibt keinen bewertbaren Abschlussbericht. Modellfehler gegen Parserimplementierung ist als Ursache dieses Grenzfehlers nicht abschließend geklärt.

## Was wir daraus für die Nutzung lernen

1. **Qwen bleibt die stärkste breite Referenz dieser drei Profile.** Die neuen Modelle schlagen es im Gesamtbild dieser Aufgaben nicht. Für Qualität zuerst ist Qwen hier der plausibelste Startpunkt; keine Aussage über alle vorhandenen Modelle.
2. **Inkling lohnt sich als schneller Gegenkandidat für direkte Antworten.** Seine direkten Coding-Antworten bestehen alle drei Testsuiten. Bei schnellen Wissensantworten und Summaries kann der Zeitgewinn attraktiv sein; konkrete Fehlerprofile und deutsche Sprachqualität bleiben relevant.
3. **Bolt rechtfertigt den zusätzlichen Zeitaufwand hier nicht allgemein.** Beim Coding hilft ihm allerdings ein passender Werkzeug-/Datei-Workflow gegen Formatprobleme. Das ist ein konkreter Harness-Nutzen, kein genereller Qualitätsvorsprung.
4. **Für Dokumentarbeit ist die Benchmark bereits anspruchsvoller als ihre richtigen Hauptentscheidungen vermuten lassen.** Einen plausiblen Zuschlag nennen alle lesbaren Berichte; den vollständigen auditierbaren Ergebnisvertrag erfüllt niemand im Lieferantenfall. Ob jede fehlende Pflicht für den Alltag gleich schwer wiegt, sollte separat diskutiert werden. Diese Runde behält die zuvor festgelegten Regeln bei.
5. **Kein allgemeiner Harness-Sieger.** Pi/Mini liefern im Logvergleich unterschiedliche Vor-/Nachteile, Mirror/Vibe wurden ausschließlich beim Coding geprüft. Der große Offline-Schreibworkflow, weitere Harnesses und Schachtraining sind andere Experimente und bleiben zurückgestellt.

## Einzelergebnisse der direkten Texte

Alle Werte nach eingefrorener Rubrik; „—“ bezeichnet eine Eigentümerunterbrechung ohne Qualitätswert.

| Fall | Qwen | Inkling | Bolt |
| --- | ---: | ---: | ---: |
| mit-sloan-ai-climate | 94,0 | 84,0 | 88,0 |
| the-agent-company | 87,0 | 79,0 | 86,0 |
| metr-long-software-tasks | 93,0 | 82,5 | 77,0 |
| confidence-intervals | 91,5 | 92,0 | 86,0 |
| confidence-intervals-transfer | 59,0 | 87,0 | 86,5 |
| mrna-vaccine-mechanism | 92,0 | 61,5 | 76,0 |
| interest-rates-and-inflation | 88,0 | 76,0 | 68,5 |
| medical-screening-bayes | 90,5 | 81,0 | 81,5 |
| antibiotic-resistance | 90,5 | 76,0 | 80,0 |
| renewable-electricity-matching | 74,0 | 65,0 | 75,0 |
| distributed-payment-reliability | 85,0 | 88,0 | 73,0 |
| ml-evaluation-leakage | — | 87,0 | 87,0 |
| rag-grounding-evaluation | 88,0 | 85,0 | 90,0 |
| ai-transformation-value-gap | 79,0 | 59,0 | 66,5 |
| agentic-software-development-reality-gap | 79,0 | 72,0 | 58,5 |

## Methode, Grenzen und Prüfbarkeit

- **Messung:** 23 Basisfälle, 41 Aufgaben-/Ablauf-Kombinationen je Modell, drei Modelle, ein Versuch mit Seed 42 pro Zelle. 131.072 Kontexttokens je Anfrage, keine Token-Gesamtgrenze, 60 Minuten Sicherheitszeit je Versuch. Gleiche Hardware und Ollama 0.40.17; unterschiedliche, vorher vereinbarte Reasoning-/Sampling-Profile. Aussagen gelten für diese Deployments und Arbeitswege.
- **Abschlussstatus:** 112 reguläre Ausführungsabschlüsse, fünf Eigentümerunterbrechungen, zwei äußere Zeitlimits, ein natives Mirror-Limit, zwei Infrastruktur-/Parserfehler, ein Ressourcenkonflikt. Die sechs extern zensierten Positionen gehen nicht als Modellfehler in Erfolgsnenner ein. Budget-/Transportfehler bleiben als Betriebsergebnis sichtbar. Fehlende Qualitätsurteile und unvollständige Tokenverbräuche bleiben unbekannt.
- **Urteile:** 44 schemavalide Einzelurteile, danach 43 Paarvergleiche, zusätzlich 29 Quellenprüfungen. Ursprüngliche Fälle, Rubriken, Schemas, Quellendateien, Antworten und historische Scores bleiben unverändert. Die bestehenden automatischen Verifier wurden aus ihren gespeicherten Ergebnissen gelesen; keine neuen Kandidatenprogramme ausgeführt.
- **Maskierung:** neue zufällige Kandidaten-IDs; alle Einzelurteile vor Paarvergleich, alle Urteile und Quellenprüfungen vor analytischer Modellzuordnung festgeschrieben. Der Operator kannte Modellmenge und Ablaufplan; dies ist keine unabhängige vollständig verblindete Bewertung und keine Messung von Judge-Übereinstimmung. Kein bezahlter Judge-API-Aufruf.
- **Bewertungsfehler offengelegt:** Beim Inkling-Post zu Coding Agents wurden die Statuswerte der ersten beiden Evidenzkriterien beim Kodieren vertauscht. Der eingefrorene Wert 72,0 bleibt erhalten; die beabsichtigte Kodierung ergäbe rechnerisch 72,5. Diese Differenz ändert keine Schlussfolgerung. Ein gesondertes Erratum wurde vor dem Öffnen der Modellzuordnung gespeichert.
- **Interpretation:** kleine Entwicklungsaufgaben und nur ein Seed erlauben keine belastbaren Zuverlässigkeitswahrscheinlichkeiten, Signifikanzbehauptungen oder allgemeine Rangliste. Auch gute Kernentscheidungen sind von formaler Belegvollständigkeit und materieller Quellentreue zu unterscheiden. Materiale Quellenfehler sind beurteilt, nicht vollständig deterministisch bewiesen; bei Grenzfällen ist menschliches Review sinnvoll.
- **Integrität:** alle 123 Zell-Freeze-Dateien und 11.501 darin gebundenen Artefakte vor Bewertung geprüft; 494 ursprüngliche plus sieben Amendment-Quellbindungen unverändert. Die Ausführungsepochen enthalten zusätzliche Abschlussbindungen; deren ursprünglicher Abschluss nennt 11.642 geprüfte Hashes. Urteile, anonymisierte Antworten, Zuordnungen und vollständige Laufprotokolle bleiben privat.

Private Belege liegen unter `results/agentic-studies/profiled-core-evaluation-v0.1/evaluation-20261130/`: `evaluation-plan.json`, `intake-frozen.json`, `evaluation-v0.2/scalar-freeze.json`, `evaluation-v0.2/pairwise-freeze.json`, `supplemental-freeze.json`, `analytical-reveal.json` und `judge-encoding-erratum.json`. Das ursprüngliche Run-Verzeichnis bleibt unverändert. Die JSON-Auswertung enthält pro Zelle Run-ID, Ergebnislagen, Prüfgründe, Qualität und Laufzeit. Es gibt keine neue Modellgenerierung und keine öffentliche Veröffentlichung aus dieser Auswertung.
