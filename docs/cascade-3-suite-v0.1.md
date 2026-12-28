# Nemotron Labs Cascade 3 · regulärer Vergleich

Vor der Messung am 25. Dezember 2026 festgelegt. Für das installierte
Ollama-Paket `robit/nemotron-labs-cascade-3-30b-a3b:q8_0` gelten die
mit dem Nutzer abgestimmten Paketvorgaben. Thinking ist an (boolescher
Schalter), Temperatur 1,0 und top_p 0,95. Die übrigen Sampling-Parameter
bleiben bei den Vorgaben der Laufzeit. Kein Zusatz zum Systemprompt.

Ollama 0.40.25, GGUF Q8_0, Renderer und Parser `nemotron-3-nano`.
Das ausgewählte Manifest hat die Kennung
`ab9bc5828a249d63a47169b906d5c8ba84cb71b253265394259916ff0c3506de`.
Geprüft werden das Manifest, die Größe der Gewichtsdatei und der Hash
des GGUF-Metadatenbereichs. Der Tokenizer des laufenden Modells zählt
den gerenderten Prompt einschließlich seiner Sondertokens. Die Zahl
muss für jede vollständige Anfrage mit Ollamas Verbrauch übereinstimmen.

## Plan

1. Die 15 Ablauftests mit simulierten Antworten und gesperrter echter
   Generierung prüfen die Anbindung einschließlich der installierten CLIs.
2. Erst die Tokenzählung mit einem Ausgabetoken, dann je eine Leseaufgabe
   mit Mini, Pi, Mirror und Vibe. Maximal 15 Modellaufrufe für die fünf
   Proben zusammen. Beim ersten Fehler stoppen und Befund sichern.
3. Nach fünf erfolgreichen Proben die 86 Positionen des bisherigen
   Vergleichs gegen beide Qwen-Archive prüfen und die Profilentscheidung
   an die Prüfsumme des Plans binden. Die früheren Ergebnisse bleiben erhalten.
4. Pro Versuch 30 Sekunden leeres Ollama vor dem Start, Speicherdruck und
   andere Verbraucher überwachen. Am Ende nur das geprüfte Modell entladen.
   Keine automatische Wiederholung. Eine Fortsetzung umfasst nur ungestartete Positionen.

## Messung

25 Aufgaben mit 43 Kombinationen aus Aufgabe und Ablauf, Seeds 42 und
314159. Darunter 20 Wissensfragen, sechs Zusammenfassungen, vier Beiträge,
vier praktische Texte, 30 Coding-Versuche, zwölf Loganalysen und zehn
Dokumententscheidungen. Die 30 Coding-Versuche verwenden die direkte
Antwort, Mini, Pi, Mirror und Vibe auf je drei Aufgaben mit zwei Seeds.

131.072 Kontexttokens je Anfrage, Ausgabe bis zum verbleibenden Kontext,
kein Token-Gesamtlimit. Die Sicherheitsgrenze beträgt 60 Minuten pro
vollständigem Versuch. Für Mirror gelten zusätzlich 600 Sekunden je Anfrage.
Der maximale Modellkontext von 1.048.576 Tokens wird hier nicht getestet.

Die [gemeinsamen Bewertungsregeln](comprehensive-evaluation-v0.1.md)
und die [Qwen-Referenzen](../reports/qwen4-vs-qwen38-v0.1.md) gelten
für die nachgelagerte Auswertung. Die älteren Qwen-Messungen stammen aus
anderen Ollama-Versionen. Ein technischer Abschluss belegt noch keine
inhaltliche Qualität.
