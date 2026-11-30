# Restproben abgeschlossen: Werkzeugweg und Antwortgenauigkeit getrennt

Stand: 26. November 2026. Die fünf freigegebenen Restproben sind ausgeführt:
**vier vollständig bestanden, eine mit korrektem Dateizugriff und fehlerhafter
Abschlussantwort.** Keine Zeitüberschreitung, keine gemeldete Fremdlast, alle
Modelle nach dem jeweiligen Versuch entladen.

Qwen bleibt wie vereinbart auf `xhigh`, Inkling auf `max`, Bolt auf Thinking
`true`. Die Registry ist `models/core-comparison-profiles-v0.2.json`. Die ältere
Registry und alle früheren Ergebnisse bleiben unverändert.

## Stand je Kombination

| Profil | Mini JSON-Aktionen | Pi | Mirror | Vibe |
| --- | --- | --- | --- | --- |
| Bolt / Thinking an | bestanden | bestanden | bestanden | Dateizugriff funktioniert; exakte Abschlussantwort fehlgeschlagen |
| Inkling / max | bestanden, mit Originalprompt | bestanden | bestanden | bestanden |
| Qwen 3.8 / xhigh | bestanden, mit Originalprompt | bestanden | bestanden | bestanden |

Mini bezeichnet hier den gemeinsamen JSON-Payload, das Aktionsschema, den
strikten Parser und den echten Lese-/Abschlusshelfer. Pi, Mirror und Vibe liefen
als installierte CLIs unter der Betriebssystem-Sandbox. Das sind kleine
Schnittstellenprüfungen, keine vollständigen Coding-, Log- oder Dokumentenaufgaben.
Die technischen Promptvarianten unterscheiden sich; daraus entsteht keine
vergleichbare Geschwindigkeitsrangfolge.

## Die fünf Restproben

| Probe | Aktive Zeit | Generierte Tokens einschließlich Denken | Ursprüngliche strenge Prüfung |
| --- | ---: | ---: | --- |
| Inkling / Mini, Originalprompt | 13,73 s | 145 | bestanden |
| Qwen / Mini, Originalprompt | 11,14 s | 197 | bestanden |
| Bolt / Vibe, eindeutiger Dateipfad | 46,38 s | 200 | fehlgeschlagen: Abschlussantwort enthält Zeilennummer |
| Inkling / Vibe, eindeutiger Dateipfad | 24,35 s | 201 | bestanden |
| Qwen / Vibe, eindeutiger Dateipfad | 29,31 s | 211 | bestanden |

Jeder Versuch benötigte zwei Generierungen. Zusammen: zehn Generierungen,
954 generierte Tokens und 124,90 Sekunden aktive Versuchszeit. Leerlaufprüfungen
vor jedem Versuch und die Vorbereitung sind darin nicht enthalten.

## Was sich bei Inkling geklärt hat

Mit dem unveränderten Original-Mini-Systemprompt erzeugt Inkling die richtige
JSON-Leseaktion, erhält die echte Dateibeobachtung und beendet den Versuch mit
dem richtigen Wert. Das Thinking-Profil `max` blieb unverändert.

Die frühere Probe mit verkürztem Prompt war nach 53,38 Sekunden und 1772 Tokens
ohne Leseaktion beendet worden: Inkling erklärte, kein natives Lesewerkzeug zu
sehen. Der Originalprompt beschreibt die verfügbaren JSON-Aktionen ausdrücklich.
Der neue Erfolg stützt die Erklärung eines missverständlichen Aktionsvertrags im
künstlichen Kurzprompt. Er belegt keine allgemeine Überlegenheit eines Prompts
oder Reasoning-Profils; es gibt jeweils nur einen Versuch pro Bedingung.

Die alte Probe bleibt fehlgeschlagen. Sie wird weder ersetzt noch nachträglich
als bestanden gewertet. Qwen besteht die nun ebenfalls ausgeführte Mini-Probe.

## Der verbleibende Bolt/Vibe-Fehler

Mit eindeutigem Dateipfad ruft Bolt unmittelbar das richtige Vibe-Lesewerkzeug
auf. Vibe liefert den Dateiinhalt mit einer vorangestellten Zeilennummer zurück.
Bolt übernimmt diese Darstellung in seine Abschlussantwort:

- Erwartet: `QUAL-…`
- Ausgegeben: `1→QUAL-…`

Die Platzhalter stehen für den jeweils frischen zufälligen Prüfwert. Die
tatsächliche Datei enthält keine Zeilennummer. Der korrekte Prüfwert war weder
in der Aufgabenanweisung enthalten noch vorher für das Modell sichtbar.

Fünf der sechs ursprünglichen Einzelprüfungen bestehen: CLI-Rückgabecode,
Prüfwert im echten Werkzeugergebnis, unveränderte Arbeitsdatei, reguläres
Generierungsende und vollständige Prozessbereinigung. `exact_final_nonce=false`
und `qualified=false` bleiben unverändert. Es gab keine Antwortnormalisierung,
Wiederholung oder erleichterte Prüfung.

**Der Werkzeugweg funktioniert; die Aufgabe wurde nicht exakt erfüllt.** Die
Zeilennummer aus der Darstellung wird als Dateiinhalt behandelt. Das ist ein
nützlicher Befund zur Quellentreue des Gesamtsystems, kein Netzwerk- oder
Werkzeugtransportfehler. Für einen tatsächlichen Qualitätsvergleich sollte die
Kombination mit ihrem Fehler sichtbar bleiben.

## Vollständigkeit und Erhaltung der Evidenz

Der vorbereitete Fünferlauf stoppte nach dem Bolt/Vibe-Fehler automatisch. Die
beiden nie gestarteten Vibe-Zellen für Inkling und Qwen wurden anschließend in
einer separat eingefrorenen Fortsetzung unter denselben Kriterien ausgeführt.
Damit wurde der Auftrag für alle fünf Zellen abgeschlossen. Bolt wurde nicht
wiederholt; es gab keine zusätzliche Modell-/Harness-Kombination.

- Ursprünglicher Restplan: `original-prompt-preparation-20261125T193758Z`, SHA256
  `a915375f9afb38e07f36ed9add0a019fe9bd4e29c7419893d326ffde32c87523`.
- Nur die beiden ungestarteten Zellen: `unstarted-vibe-20261125T203643Z`, SHA256
  `d6794627fe49ff1a181796ea3342224d010f59c3b71247cee3c870bff5d55e75`.
- Alle Runden zusammen: 17 Versuche, 14 strenge Erfolge, drei strenge Fehlschläge,
  32 abgeschlossene Generierungen, ein zusätzlicher vor Generierung blockierter
  Request, 6086 generierte Tokens und keine Zeitüberschreitung. Frühere
  fehlgeschlagene Promptvarianten sind in diesen Zahlen enthalten.
- Für die jeweils zuletzt geprüften zwölf Modell-/Schnittstellenkombinationen:
  Werkzeugtransport 12/12, ursprüngliche strenge Aufgabenerfüllung 11/12.
  Die Transportspalte ist eine nachträgliche Auswertung bestehender Einzelchecks,
  keine geänderte Qualifikationsregel und kein nachträgliches Alles-bestanden.
- Alle vier Ausführungsstände mit ihren Quellenbindungen und Artefakten sind
  unverändert geprüft. Ebenso 112 geschützte historische Dateien, die frühere
  Qwen-Kalibrierung und der alte Bericht v0.1. Die Laufzeitquellen wurden in dieser
  Runde nicht geändert; eine neue Offline-Testserie war dafür nicht erforderlich.

Kontext weiterhin 131072 Tokens je Anfrage, 60 Minuten Sicherheitsgrenze je
vollständigem Versuch, kein Token-Gesamtlimit. Jede abgeschlossene Anfrage wurde
auf wirksames Thinking, tatsächlichen Kontext und exakte Eingabe-Tokenzählung
geprüft. Das belegt keine Speicherstabilität bei vollständig gefülltem Kontext.

## Folgerung für den nächsten Schritt

Die grundlegenden Werkzeugwege sind nun für alle drei Profile beobachtet. Die
Ergebnisse liefern noch keine Rangfolge für reale Wissens-, Coding- oder
Dokumentenaufgaben und keinen Nachweis für alle Schreib-/Shell-/Testwerkzeuge,
Komprimierung oder lange Frontend-Zeitgrenzen.

Als Nächstes ist der ausführbare, vorab eingefrorene Vergleichsplan für die 123
vereinbarten Kombinationen sinnvoll. Dabei sollten Aufgabenfehler und technische
Abbruchgründe ausdrücklich getrennt werden: Eine falsche Antwort erhält ihr
Ergebnis; weitere unabhängige geplante Fälle können nach sicherer Bereinigung
folgen. Unsichere Bereinigung, veränderte Quellen oder störende Fremdlast stoppen
den Lauf. Diese Regel muss vor dem großen Lauf feststehen.

**Der große Vergleich ist noch nicht gestartet.** Die beiden alten Fehlschläge
und der neue Bolt/Vibe-Exaktheitsfehler bleiben nachvollziehbar erhalten.

Maschinenlesbare Einzelwerte und Nachweise:
[core-profile-live-qualification-v0.2.json](core-profile-live-qualification-v0.2.json).
Früherer Teilstand:
[core-profile-live-qualification-v0.1.md](core-profile-live-qualification-v0.1.md).
