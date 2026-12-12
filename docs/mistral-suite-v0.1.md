# Vollständiger Mistral-Vergleich v0.1

Diese Ergänzung umfasst beide angeforderten Q8-Modelle: Mistral Small 3.2 24B
mit Temperatur 0,15 und Ministral 3 14B Reasoning mit Temperatur 1,0. Die übrigen
expliziten Samplerwerte bleiben top_p 0,9, top_k 40, min_p 0,
repeat_penalty 1 und presence_penalty 0. Die Modellgewichte und die erprobte
native Anbindung v0.5 bleiben unverändert. Ollama wird auf **0.40.22** gebunden.

Jedes Modell erhält dieselben 25 bekannten Entwicklungsaufgaben und 43 passenden
Aufgaben-/Ablauf-Kombinationen wie die bisherige Suite. Die Seeds 42 und 314159
ergeben 86 neue Versuche je Modell, insgesamt **172**. Keine frühere Antwort wird
ersetzt oder als neue Wiederholung übernommen. Beide Modelle bearbeiten jeweils
dieselbe Aufgabe direkt nacheinander; die Modellreihenfolge ist im zweiten Seed
umgekehrt. Jeder Versuch beginnt mit leerem Ollama. Das macht aus den früheren,
unter anderen Profil-/Runtimebedingungen erhobenen Referenzen keinen neuen
kontrollierten Lauf.

## Technische Zulassung und verbleibender Fehler

Die Quellen und Rohbelege der abschließenden technischen Runde werden erneut
geprüft. Beide Modelle bestehen Tokenparität, Mini, Pi und Mirror. Bei Vibe sind
echter Dateizugriff, erfolgreicher Transport, normales Ende und Bereinigung
belegt; die Endantwort kopiert jedoch die Zeilendarstellung `1→`. Der strikte
Prüfwertvergleich bleibt bei beiden fehlgeschlagen: **acht von zehn** strikten
Prüfpunkten, bei zehn nachgewiesenen Transport-/Werkzeuganbindungen.

Der konkrete Messplan schlägt vor, diese funktionierende Vibe-Anbindung mit dem
erhaltenen Formatfehler zuzulassen. Dafür ist eine ausdrückliche Entscheidung
vor Ausführung vorgesehen. Keine Antwort wird umgeschrieben, keine Zeilennummer
nachträglich entfernt und kein Benchmarkvertrag gelockert. Die späteren
Aufgabenergebnisse werden unabhängig nach ihren bisherigen Regeln geprüft.

Die Vorbereitung erzeugt keine Modellantwort und keine Ausführungsfreigabe.
Der Eigentümer legt die endgültigen Leistungsprofile gemeinsam mit dem Operator
fest. Eine separate Autorisierung muss Plan, Profilkopien, Auswertung und
Zulassungsbelege per SHA-256 binden. Die Katalogkennzeichnung als technisches
Startprofil ist keine vorweggenommene Leistungsprofil-Freigabe.

## Anbindung der bestehenden Abläufe

Historische Kernel, Prompts und Verifier werden nicht geändert. Die neue
Laufzeitkomposition versorgt sie mit dem expliziten Kontext, Sampler und einer
gemeinsamen Deadline. Ihre alten Thinking-Felder bleiben reine Client-Hinweise;
der echte native Mistral-Aufruf enthält weiterhin keinen erfundenen
`think`-Schalter. Ministral erhält den vollständigen Herstellerprompt.

Für Ministral kennzeichnet Pis neu erzeugte Modellkonfiguration das Modell als
Reasoning-fähig und verwendet die UI-Stufe `high`, wie in der technischen Probe.
Das ist kein nativer Ollama-Effortparameter. Konfigurationen werden vor ihren
Hashes erzeugt. Mini erhält ausschließlich den tatsächlich zurückgegebenen
Denkverlauf für Folgeaufrufe. Das echte native JSON-Schema und der strikte
Aktionsparser bleiben erhalten. Die beiden praktischen Textaufgaben verwenden
unverändert die vorhandenen Quellenpakete und jeweils einen Modellaufruf.

Die verlustfreie Framing-Bedingung der technischen Proben bleibt bestehen:
native Events werden sofort gespeichert, Client-Antworten erst nach vollständiger
nativer Antwort weitergereicht. Mirrors eigene 600-Sekunden-Grenze je Anfrage
bleibt erhalten. Nur die bestehende, vollständig belegte Deadline-Signatur wird
als lokaler Aufgabenfehler behandelt; unbekannte Transportfehler stoppen den Lauf.

## Betrieb, Unterbrechung und Bewertung

Gemeinsam gelten 131.072 Kontexttokens je Anfrage, der tatsächlich verbleibende
Kontext für Denken/Antwort, kein Token-Gesamtlimit und 60 Minuten Sicherheitszeit
je vollständigem Versuch. 172 Stunden addierte aktive Höchstzeit sind **keine
Laufzeitprognose**. Gates, Pausen und Bereinigung liegen separat. Direkte Antworten
verwenden eine Anfrage; 10.000 Modellanfragen und 20.000 Controller-Schritte
sind Notgrenzen autonomer Versuche.

Vor jedem Versuch gelten ein exklusives 30-Sekunden-Gate, exakte Modell-/Runtime-
Prüfungen und normaler macOS-Speicherdruck. Der Monitor erlaubt höchstens die
bisherigen 60 Sekunden Ausfall reiner Statusabfragen. Fremde Last, Dienststarts,
Identitätsänderungen und fehlgeschlagene Bereinigung bleiben Stopps mit Belegen.

`pause-after-cell.json` pausiert nach dem aktuellen Versuch. SIGTERM beendet
einen eigenen laufenden Worker kontrolliert. Begonnene Versuche sind terminal;
eine Fortsetzung startet ausschließlich noch ungestartete Positionen. Alte
Fehler und Unterbrechungen bleiben erhalten. Jede Pause und jeder technische
Stopp erhält einen Grund, Rohbelege sowie eingefrorene Dateien und Tokenwerte.

Die [bestehende Bewertungsmethode](comprehensive-evaluation-v0.1.md) gilt mit
denselben Rubriken, Mindestanforderungen, Quellenprüfungen und getrennten
Lesbarkeitsurteilen. Ihre alten Sechs-Modell-Zahlen und Runtimeangaben beschreiben
die historische Kohorte. Für diese Ergänzung sind höchstens 68 neue skalare
Texturteile, 44 Quellenprüfungen und 60 Coding-Positionen vorgesehen. Ein späterer
Vergleich beider Neuzugänge mit den bisherigen sieben Modellen umfasst höchstens
510 neue Paarurteile gleicher Aufgabe, gleichen Ablaufs und gleicher Wiederholung.
Fehlende auswertbare Antworten erzeugen keine erfundenen Inhaltspunkte.

Vorbereitung, Rohversuche und Zuordnungen bleiben lokal. Eine Veröffentlichung
erfolgt ausschließlich durch den bereinigten Export und dessen Datenschutz- und
Offline-Testprüfungen.
