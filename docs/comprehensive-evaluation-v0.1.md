# Gemeinsame Bewertung und Laufplanung v0.1

Diese Festlegung gilt für das Sechs-Modell-Programm mit 25 bekannten Aufgaben,
43 passenden Aufgaben-/Ablauf-Kombinationen je Modell und zwei Wiederholungen.
Sie wird vor neuen Benchmark-Generierungen eingefroren. Es handelt sich um
Entwicklungsmaterial mit bereits bekannten früheren Antworten, keinen Holdout.

## Technische Zulassung ist kein bestandenes Aufgabenergebnis

Der Eigentümer hat bestätigt, Lightning/Vibe unverändert aufzunehmen. Seine
technische Probe bleibt fehlgeschlagen: Der echte Dateiwert wurde mit einem
unerwünschten Zeilenpräfix ausgegeben. Belegte Werkzeugfähigkeit, richtige
Kontrollweitergabe und sauberes Ende rechtfertigen die Schnittstellenzulassung.
Sie ersetzen keine exakte Aufgabenbefolgung. Kein bestehender Status wird von
`false` auf `true` gesetzt; die Zulassung erhält einen eigenen Beleg.

Die vorgeschalteten Proben werden nicht als Ergebnisse der 25 Aufgaben gezählt.
Im eigentlichen Vergleich gelten dieselben Aufgabenverträge für alle Modelle.
Es gibt keine allgemeine Ausnahme für Präfixe, Formatfehler oder falsche Inhalte.

## Was bewertet wird

Die Auswertung berücksichtigt alle 516 geplanten Positionen, einschließlich
117 anrechenbarer Rohversuche aus dem vorherigen Lauf. Darunter sind fünf echte
Fehlversuche; sie werden nicht gegen erfolgreiche Antworten ausgetauscht.
399 Positionen brauchen neue Versuche: zunächst 141 mit Seed 42, danach 258
mit Seed 314159. Alle sechs Modelle erhalten dieselben Aufgaben und Abläufe.

Die sechs früheren äußeren Unterbrechungen bleiben als zusätzliche historische
Belege sichtbar. Ihre sechs ausdrücklich vorgesehenen neuen Versuche bekommen
neue Identitäten. Die alten Zellen werden weder fortgesetzt noch überschrieben.
Neu unterbrochene Versuche werden nicht automatisch wiederholt; eine etwaige
weitere Ergänzung benötigt einen gesonderten, sichtbaren Plan.

Alte Qualitätsurteile bleiben unverändert. Auswertbare alte und neue Rohantworten
werden nach diesem gemeinsamen Verfahren neu beurteilt. Die Herkunft und
Abbruchgründe werden gesichert, nicht durch neue Bewertungen überschrieben.

| Aufgabenfamilie | Geplante Positionen | Maßgebliche Bewertung |
|---|---:|---|
| Zusammenfassung | 36 | vorhandene fallbezogene Rubrik, Fakten/Ideen, Sprache und harte Regeln |
| Wissen | 120 | vorhandene Fakten/Ideen, Erklärung, Geltungsbereich, Klarheit und harte Regeln |
| Quellengebundene kurze Texte | 24 | vorhandene Evidenz-/Gedankenanforderungen, Sprache und harte Regeln |
| Coding | 180 | vorhandene Artefaktverträge und öffentliche/verdeckte Tests; Transport separat |
| Logs | 72 | vorhandener strukturierter Vertrag plus Prüfung aller wesentlichen Freitextbehauptungen |
| Dokumente verschiedener Formate | 60 | vorhandene Entscheidungs-/Evidenzverträge plus Quellenbindung des Freitexts |
| Praktische Dokument-/Textfälle | 24 | vorhandene praktische Rubrik und Referenz, ergänzt um ungewichtete Lesbarkeitsmerkmale |

Die beiden letzten Textfälle bleiben Kalibrierungsmaterial. Ihr Merkmal
`scored_benchmark_case: false` wird nicht geändert. Ihre Ergebnisse bilden einen
eigenen Entwicklungsblock, keine zusätzliche unabhängige Bestätigung.

## Kriterien und beobachtbare Grenzen

Für die 15 kurzen Textaufgaben gelten die vorhandenen Benchmark-Cards,
Judge-Anweisungen und Schemas unverändert. Abdeckung, Dimensionspunkte,
Längen-/Sprachregeln und Fehlerkappen werden nach diesen Dateien berechnet.
Die Quellen und Aufgabenstellung bestimmen die Richtigkeit, keine Modellnamen,
Laufzeiten, Reasoning-Texte oder bevorzugten alten Formulierungen.

Für die praktischen Texte gelten die bisherigen Gewichte:
Sachtreue 35, Geltungsbereich/Unsicherheit 15, Synthese 20, Nutzen 20, Sprache 10.
Die Dimensionen werden jeweils von 0 bis 4 bewertet. Eine belegte wesentliche
Verzerrung, die Entscheidung, Evidenz oder Kernaussage verändert, macht die
gelieferte Fassung unbrauchbar, auch bei hoher Gesamtpunktzahl. Der Prüfer muss
Antwortzitat, Referenz-Fakt und Auswirkung belegen. Eine bloß optionale fehlende
Zahl ist kein automatisch schwerer Fehler; Zielwortzahlen sind hier Richtwerte.

Zusätzlich werden gemäß vorhandener Textbewertung v0.2 sichtbare Gliederung,
Verständlichkeit, Lesefluss und Grammatik jeweils mit Beleg beschrieben. Diese
vier Merkmale sind ungewichtet und werden nicht nachträglich in den Punktwert
eingerechnet. Gelieferte Fassung und mögliche Redaktionsgrundlage bleiben
getrennte Urteile. Reparaturvorschläge sind keine gemessene Nachbearbeitungszeit
und kein bereits verbesserter Text. Neue gemeinsame Urteile heißen `new_review`;
sie übernehmen keine eingefrorenen Pilotpunkte.

Die bestehenden Lesbarkeitsanker werden hier ohne private Pilotzuordnungen
wiedergegeben:

| Merkmal | Schwach: 1 | Gut mit begrenzter Nacharbeit: 3 | Sehr gut: 4 |
|---|---|---|---|
| Sichtbare Struktur | Aussagen schwer auffindbar, unklare Absatzfunktionen | Hauptaussage und Begründung klar gegliedert | Gliederung trägt die Argumentation; Details verdecken die Entscheidung nicht |
| Verständlichkeit | Unklare Begriffe, Bezüge oder überladene Sätze | Gedankengang ohne wiederholtes Entschlüsseln verständlich | Präzise und unmittelbar verständlich für die konkrete Zielgruppe |
| Lesefluss | Hölzern, stockend oder unnötig umständlich | Überwiegend natürliche Formulierungen und Übergänge | Flüssig, prägnant und gut verbunden, ohne Bedeutungsverlust |
| Sprachliche Korrektheit | Häufige Grammatikfehler, falsche Wörter oder Sprachwechsel | Korrektes Deutsch mit wenigen lokalen Korrekturen | Sprachlich sauber und durchgehend idiomatisch |

0 bedeutet fehlend oder grundlegend misslungen, 2 erhebliche Nacharbeit.
Jedes neue Merkmalsurteil braucht Begründung und eine tatsächliche Antwortstelle.
Die bloße Anzahl von Überschriften begründet keine Strukturqualität.

Bei Logs und Dokumententscheidungen genügt eine richtige Kernaussage oder ein
automatischer Pass nicht. Zahlen, Bezugsgruppen, zeitlicher Status, Quellenbezug,
wesentliche Schlussfolgerungen und Ursachenbehauptungen werden gegen die
Originalbelege geprüft. Wesentlich falsche oder unbelegte Behauptungen verhindern
die vollständige Akzeptanz. Begründete, klar gekennzeichnete Ableitungen bleiben
zulässig. Vorhandene Vertragserfüllung und ergänzende Quellenprüfung werden als
getrennte Befunde gespeichert; es wird kein neuer numerischer Prosa-Score erfunden.

Bei Coding bleiben Artefaktkorrektheit, Transport, Ressourcenintegrität und
vollständige Akzeptanz getrennt. Bestehende Tests werden nicht als Reaktion auf
eine Modellantwort geändert. Ein bestandenes Artefakt kann bei gescheitertem
Transport weiterhin als Artefakterfolg ausgewiesen werden.

## Fehlversuche und fehlende Antworten

* Reguläre Antworten werden anhand der jeweiligen Rubrik beurteilt. Ein regulär
  abgeschlossener leerer Text kann deren vorhandene Nullpunktregel auslösen.
* Ein Timeout, Parser-/Transportfehler oder lokales Harness-Limit bleibt ein
  Betriebs-/Systemfehler. Eine fehlende auswertbare Antwort erhält keinen
  erfundenen Wissens- oder Sprachscore. Fehlversuche bleiben im Zuverlässigkeits-
  und Aufgabenabschlussbericht sichtbar.
* Eigentümerpausen und belegte fremde Last werden separat als äußere
  Unterbrechungen ausgewiesen, nicht als Modellfehler null. Auch ein Ausfall der
  Überwachung wird als solcher dokumentiert und nicht in eine Inhaltsdiagnose
  umgedeutet. Unbekannte Ursachen oder Tokenverbräuche bleiben unbekannt.
* Teiltexte nach Abbrüchen können diagnostisch gelesen werden. Sie ersetzen
  keine vollständig gelieferte Antwort und keinen begonnenen Versuch.

Ein ausdrücklich beendeter API-Aufruf mit `done_reason: length` ist gesondert
zu behandeln: Liegt ein auswertbarer, übermittelter Antworttext vor, gelten die
in der jeweiligen Textrubrik bereits vorgesehenen Trunkierungs-/Fehlerkappen.
Der Versuch bleibt ein Limitfehler und ist nicht vollständig akzeptiert. Ein
nur aus einem abgerissenen Stream rekonstruierter Teiltext wird nicht als solche
übermittelte Endantwort ausgegeben. Fehlt ein auswertbarer Text, bleibt das
Qualitätsurteil unbekannt, statt aus dem Betriebsfehler einen Inhaltsscore abzuleiten.

Es gibt keinen stillen Retry, automatische Antwortreparatur oder nachträgliche
Auswahl der besten Wiederholung. Jede Position und ihr Urteil bleiben verknüpft.

## Reihenfolge, Maskierung und Vergleich

1. Zunächst werden Rohartefakte, Status und Quellenbindungen verifiziert.
2. Der Evaluator erhält Quellen, Auftrag, unveränderte Rubrik und auswertbare
   Endantwort mit neuer zufälliger Kennung. Modell, Wiederholungsnummer, Herkunft,
   Laufzeit und Thinking-Ausgabe fehlen in dieser Ansicht. Die Zuordnung bleibt
   privat. Deterministische Prüfungen werden bei Bedarf quellennah nachvollzogen.
3. Codex beurteilt alle auswertbaren Antworten unabhängig anhand der Rubriken.
   Die Einzelurteile werden einschließlich Zitat-/Quellenbelegen und arithmetischer
   Validierung eingefroren, bevor die Paarbewertung beginnt.
4. Für die 17 Textaufgaben folgt eine sekundäre Paarbewertung: alle Modellpaare
   innerhalb derselben Aufgabe, desselben Ablaufs und derselben Wiederholung.
   Bei sechs Modellen sind das höchstens 510 Paare. Fehlende Endantworten werden
   ausgewiesen; sie werden nicht durch andere Seeds ersetzt. Die Seitenfolge
   wird maskiert zufällig gewählt. Paarurteile ändern keine Einzelpunkte.
5. Für Logs/Dokumente werden die ergänzenden Quellenurteile vor der analytischen
   Zuordnung eingefroren. Erst danach werden die Ergebnisse gruppiert.

Die historische Auswahl von drei Nutzerpaaren aus dem praktischen Pilot gilt
hier nicht als Ablaufvorgabe: Sie wird durch die vorstehende gemeinsame
Kohortenplanung ersetzt. Sachkriterien, Gewichte und Fehlerregeln bleiben gleich.
Die ergänzende v0.2-Lesbarkeitsbewertung gilt für alle 24 praktischen Positionen.
Der Nutzer muss nicht alle Texte oder Paare selbst beurteilen; freiwillige
Stichproben und persönliche Gesamturteile bleiben eigene, getrennte Belege.
Es gibt keinen zusätzlichen kostenpflichtigen Judge-Aufruf.

Bei vollständig identischen Bewertungsinputs (gleicher Fall/Quellenstand,
identische Antwortbytes und identische relevante Prüfzustände) kann ein einziges
neues, eingefrorenes Einzelurteil auf mehrere Positionen verweisen. Die einzelnen
Versuche und Laufzeiten bleiben erhalten; daraus werden keine zusätzlichen
unabhängigen Inhaltsbelege. Alte Urteile werden auch in diesem Fall nicht importiert.

Der Operator kennt Modelle, Ablauf und frühere Ergebnisse. Zufällige Kennungen
begrenzen Zuordnungsreize, belegen aber keine unabhängige vollständige Blindheit.
Zwei Seeds erlauben die Beobachtung von Wiederholungsunterschieden, keine
belastbaren Fehlerwahrscheinlichkeiten oder Signifikanzbehauptungen.

## Ergebnisdarstellung und Zielkonflikte

Berichtet wird je Aufgabe, Familie, Modell und Ablauf: Einzelwerte beider
Wiederholungen, vollständige Akzeptanzen, Ausfälle, fehlende Antworten und
Laufzeiten mit jeweiligem Nenner. Bedingte Qualitätsmittel werden nur auf
gemeinsam auswertbaren Aufgabe-/Ablauf-/Seed-Positionen verglichen; zusätzlich
steht immer die vollständige Abdeckung und Zuverlässigkeit daneben. Ein Modell
mit wenigen erfolgreichen Antworten soll nicht durch deren Mittel gewinnen.

Bei Texten gilt Qualität zuerst. Wesentliche Sachfehler und Unbrauchbarkeit
der gelieferten Fassung stehen vor Stil oder Tempo. Wenn Mindestanforderungen
erfüllt sind, bleiben Qualitätsdimensionen und persönliche Präferenzen sichtbar;
es gibt keinen nachträglich gewählten Universal-Score oder erzwungenen Sieger.
Es werden keine fremden Rubriken über alle sieben Familien zusammengerechnet.

Laufzeiten umfassen den dokumentierten vollständigen Versuch einschließlich
Laden, Werkzeugen und Prüfung; Leerlaufgates, spätere Entladung und Pausen sind
getrennt. Abbrüche werden nicht als schnelle Erfolge gemittelt. Alte/neue Epochen,
Modellreihenfolge und Monitor-Policy werden gekennzeichnet; keine Behauptung
eines komplett frisch randomisierten Sechs-Modell-Zeitvergleichs.

## Ausführung und Unterbrechung

Gemeinsam gelten Ollama 0.40.17, die bestätigten sechs Profile, 131.072 Kontext
je Anfrage, tatsächlich verbleibender Kontext für Denken/Antwort und kein
aggregiertes Tokenlimit. Die unabhängige Sicherheitszeit beträgt 60 Minuten je
Versuch. Die 399 Stunden addierte aktive Höchstzeit sind keine Laufzeitprognose;
Gates, Pausen und Cleanup liegen separat. Mirror behält 600 Sekunden je Anfrage.
10.000 Modellanfragen und 20.000 Controller-Schritte sind Notgrenzen je autonomem
Versuch, keine geplanten Anfragezahlen. Direkte Antworten verwenden eine Anfrage.

Vor jedem Versuch gelten Ressourcen- und Identitätsprüfungen. Die dokumentierte
neue Status-Transporttoleranz ist auf 60 Sekunden begrenzt; erkannte fremde
Modelle, Prozess-/Dienstblocker und fehlgeschlagenes Cleanup bleiben fatal.
Die 117 übernommenen Versuche hatten die frühere Monitor-Policy; keiner dieser
angerechneten Rohversuche endete mit dem neu beobachteten Status-Timeout. Diese
Abweichung wird als Herkunftsbedingung ausgewiesen, ohne alte Fehler umzuwerten.

Auf Wunsch des Nutzers wird der Controller sicher beendet, sein eigener
Prozessbaum bereinigt, nur das gebundene Modell entladen und der Stand
eingefroren. Eine spätere Fortsetzung startet ausschließlich noch ungestartete
Positionen. Ein aktiver, dabei unterbrochener Versuch bleibt unterbrochen.
Der große Lauf startet erst nach Durchsicht des konkreten Plans; dieser
Vorbereitungsauftrag startet keine Modellgenerierung.
