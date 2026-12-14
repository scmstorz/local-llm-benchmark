# Ripple als zehntes Profil

Der Vergleich verwendet die [gemeinsamen Bewertungsregeln](comprehensive-evaluation-v0.1.md)
und dieselben 25 Aufgaben wie der [Vergleich mit beiden Mistral-Modellen](../reports/comprehensive-comparison-with-mistral-v0.1.md).
Die neun bisherigen Profile behalten ihre bisherigen Ergebnisse. Ein vollständiger neuer
Durchlauf umfasst 43 Aufgaben- und Ablaufkombinationen mit jeweils zwei Seeds (42 und 314159).

| Familie | Versuche | Auswertung |
|---|---:|---|
| Wissensfragen | 20 | Fallrubrik |
| Zusammenfassungen | 6 | Fallrubrik |
| Quellengebundene Beiträge | 4 | Fallrubrik |
| Praktische Texte | 4 | Kalibrierung, Nutzbarkeit und Lesbarkeit |
| Coding | 30 | Direkt, Mini, Pi, Mirror und Vibe mit den vorhandenen Tests |
| Loganalyse | 12 | Mini und Pi, vollständiger Bericht und Quellenprüfung |
| Dokumententscheidungen | 10 | Rollout und Lieferantenauswahl, vollständiger Bericht und Quellenprüfung |

## Messbedingungen

Die technische Anbindung für `ripple-preview:65b` verwendet MLX/NVFP4 mit Ollama 0.40.22.
Das technische Startprofil übernimmt die Werte der [früheren Proben](../reports/ripple-technical-qualification-v0.1.md).
Temperatur 0,8, top_p 0,9, top_k 40, min_p 0, Wiederholungsstrafe 1 und Präsenzstrafe 0.
Der native Modellaufruf lässt den Thinking-Schalter weg. Mini übernimmt tatsächlich
zurückgegebene Denktexte in Folgeanfragen. Das Ausbleiben solcher Texte ist zulässig.

Vor der Messung werden fünf kurze Proben und die Tokenzahlen aller zugehörigen
Anfragen geprüft. Ein separater Test führt 15 Abläufe mit den installierten
Programmen, simulierten Antworten und gesperrter Modellgenerierung aus.
Die Vorbereitung sichert die Aufträge, Prüfregeln und Belege durch Prüfsummen.
Die Entscheidung des Eigentümers für das Leistungsprofil wird getrennt an den Plan gebunden.

Je Anfrage sind 131.072 Kontexttokens vorgesehen. Die Ausgabe kann den verbleibenden
Kontext nutzen. Für eine ganze Aufgabe gibt es kein Token-Gesamtlimit. Die
Sicherheitsgrenze beträgt 60 Minuten je Versuch. Mirror behält 600 Sekunden je Anfrage.
Die technischen Proben testen nur kurze Eingaben. Die maximale Speicherauslastung
bei langen Verläufen bleibt offen.

## Betrieb und Aussagekraft

Der bestehende Controller prüft vor jeder Aufgabe 30 Sekunden lang auf andere Verbraucher
und verlangt normalen macOS-Speicherdruck. Er überwacht den Versuch, beendet nur
eigene Prozesse und entlädt nach jedem Versuch ausschließlich das gebundene Modell.
Abbrüche und Pausen erhalten einen eigenen Grund. Beim Fortsetzen beginnt der Controller
ausschließlich zuvor ungestartete Positionen. Frühere Versuche werden nicht ersetzt.

Für 34 neue Texte sind höchstens 306 direkte Paarvergleiche mit den neun älteren
Profilen möglich. Zuerst werden die anonymisierten Einzelurteile festgehalten.
Für die 22 Berichtspositionen bleiben Quellenbindung und vollständige Abnahme getrennt.
Ein fehlender Abschlussbericht hat keinen erfundenen Quellenwert.
Die Messrunden unterscheiden sich unter anderem bei Ollama-Version, Kontext
und Mini-Historie. Die Ergebnisse beziehen sich auf die installierten Kombinationen.
