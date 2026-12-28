# Muse Glimmer 1.5 im Vergleich mit Qwen 3.8 und Qwen 4

**Festlegung vor der Messung am 21. Dezember 2026.** Gemessen wird die
installierte Textvariante von `muse-glimmer-1.5:latest` unter Ollama 0.40.25
auf dem bisherigen Mac. Die Aufnahme in die Messreihe setzt fünf bestandene
technische Proben voraus. Bildverarbeitung und maximaler Kontext sind keine
Gegenstände dieses Vergleichs.

## Profil und Vergleichsbedingungen

| Merkmal | Muse Glimmer 1.5 | Qwen 3.8, archiviert | Qwen 4, archiviert |
|---|---|---|---|
| Ollama-Tag | `muse-glimmer-1.5:latest` | `qwen3.8:27b-mlx` | `qwen4:35b-a3b-dflash2-nvfp4` |
| Ollama | 0.40.25 | 0.40.17 | 0.40.22 |
| Thinking | xhigh | xhigh | xhigh |
| Temperatur / top_p / top_k | 1 / 0,95 / 64 | 1 / 0,95 / 20 | 1 / 0,95 / 20 |
| Kontext je Anfrage | 131.072 | 131.072 | 131.072 |
| Mini übernimmt vorhandenen Denktext | ja | frühere Version | ja |

Für Muse gelten die vom lokalen Artefakt ausgewiesenen Sampling-Werte.
Diese entsprechen [Metas Evaluationsmethodik](https://research.meta.ai/static/muse-glimmer-1-5-evaluation-methodology)
und dem [Ollama-Eintrag](https://ollama.com/library/muse-glimmer-1.5).
Das lokale MLX-Paket verwendet Safetensors, NVFP4 und ein DFlash2-Hilfsmodell.
Die Bindung erfolgt an den vollständigen Digest
`48d59e0e5f2db7772de3d77408f35ee67da3ee92d29a181ff4fed31e64c1e156`,
die installierte Version, den Renderer `glimmer-1.5`, den Parser `glimmer`
und die geprüfte `tokenizer.json` aus demselben Artefakt.
Aus dem Vorhandensein des Hilfsmodells folgt keine gemessene Beschleunigung.

## Nachtrag vor Position 1 am 21. Dezember

Im ursprünglichen Prüfplan (Commit `0ca59d8`) bestand die Tokenprobe.
Bei der ersten Mini-Antwort lieferte Ollama vor der passenden JSON-Aktion
den Satz „Reading probe.txt to capture its exact value.“ im selben sichtbaren
Text. Mini wies die Antwort zurück. Kein Werkzeug wurde ausgeführt.
Der aufgezeichnete Strom lässt offen, an welchen Empfänger Muse den
ersten Satz adressiert hatte. Siehe [Metas Beschreibung der Nachrichten](https://dev.meta.ai/docs/muse-glimmer/prompting)
und [Ollamas Behandlung der Empfänger](https://github.com/ollama/ollama/blob/v0.40.25/model/parsers/glimmer.go#L161-L177).

Nach Rücksprache gilt im zweiten Prüfplan und in der zugehörigen Messung
für die vier Mini-Aktionsschemata folgender Zusatz zum Systemprompt von Muse.

> This is a JSON-only interface. Never send messages to "commentary" or give progress updates. Send exactly one visible message to "user" containing only the required JSON action.

Das betrifft 16 Positionen (6 Coding, 6 Loganalyse, 2 Rollout und 2
Lieferantenauswahl). Alle 70 übrigen Positionen einschließlich der beiden
direkten strukturierten Berichte bleiben ohne Zusatz. Die historischen
Qwen-Systemprompts enthielten diesen Hinweis nicht. Die 16 Vergleiche
betreffen damit auch diese Anpassung der Modellanbindung. Auftrag, Schema,
Parser und Abnahme bleiben unverändert. Kein Begleittext wird entfernt.
Der erste Fehlversuch bleibt im eigenen Prüfprotokoll. Für den neuen Plan
gelten erneut alle folgenden Bedingungen.

## Reihenfolge und Abnahme

1. Alle 15 Ablauftests mit simulierten Antworten und gesperrter echter
   Modellgenerierung ausführen. Die Übergabe der Sampling-Parameter,
   Denkstufe und Kontextgrenzen für native und übersetzte Aufrufe prüfen.
2. Separat die Tokenzählung mit einem Ausgabetoken prüfen. Danach je ein
   echter Leseauftrag mit Mini, Pi, Mirror und Vibe. Maximal 15 Modellanfragen
   für alle fünf Proben zusammen. Beim ersten Fehler stoppen und Belege
   sichern. Keine stillen Wiederholungen und keine Lockerung der Abnahme.
3. Vor der Leistungsmessung alle Proben einschließlich Tokenzahlen,
   Werkzeugnutzung und Abschlusszustand prüfen. Die Aufträge und Seeds
   gegen beide archivierten Qwen-Profile abgleichen und die vorab getroffene
   Profilentscheidung an die Prüfsumme des Messplans binden.
4. Vor jedem Versuch mindestens 30 Sekunden freies Ollama und normalen
   Speicherdruck prüfen. Ein Versuch hat 60 Minuten einschließlich aller
   Schritte, bei Mirror zusätzlich 600 Sekunden je Anfrage. Pro Anfrage
   darf die Ausgabe den Rest des Eingabefensters nutzen. Es gilt kein
   Token-Gesamtlimit. Nur das gebundene Modell entladen. Abbruchgründe
   protokollieren und ausschließlich ungestartete Positionen fortsetzen.

## Gemeinsame Messung

25 Aufgaben, 43 Kombinationen aus Auftrag und Ablauf, Seeds 42 und 314159.
Die 86 Versuche verteilen sich auf Wissen (20), Zusammenfassungen (6),
LinkedIn-Beiträge (4), praktische Kalibrierungstexte (4), Coding (30),
Loganalyse (12) und Dokumententscheidungen (10). Die Seeds tragen die
Zuordnung, ohne identische Zufallsverläufe zu garantieren.

Grundlage sind die [gemeinsamen Bewertungsregeln](comprehensive-evaluation-v0.1.md)
und die [Qwen-Referenzen](../reports/qwen4-vs-qwen38-v0.1.md). Bei
höchstens 34 Texten die anonymisierten Einzelurteile vor Paarvergleichen
sichern. Bis zu 22 Quellenprüfungen der strukturierten Berichte getrennt
ausweisen. Fehlende Antworten erhalten keine fiktiven Qualitätsnoten.
Zeiten nur bei beidseitigem Abschluss vergleichen und Ausfälle sichtbar
halten. Der Vergleich gilt für diese installierten Systeme und Zeitpunkte.
Die menschliche Verwendbarkeit wird mit den automatischen Urteilen allein
nicht bestimmt. Die früheren Ergebnisse bleiben unverändert.
