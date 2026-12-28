# Qwen 4 DFlash2 und Qwen 3.8 im lokalen Einsatz

**Festlegung vor der Messung am 18. Dezember 2026**

Welche der beiden installierten Qwen-Varianten liefert im Alltag die besseren
Ergebnisse, mit welchen Wartezeiten und wie zuverlässig? Die Referenz besteht
aus den 86 ausgewerteten Positionen für Qwen 3.8 im
[abgeschlossenen Vergleich](../reports/comprehensive-comparison-with-ripple-v0.1.md).
Alle früheren Bewertungen bleiben erhalten. Die Arbeit am Router pausiert.

| Merkmal | Qwen 3.8, archiviert | Qwen 4, neu |
|---|---|---|
| Ollama-Tag | `qwen3.8:27b-mlx` | `qwen4:35b-a3b-dflash2-nvfp4` |
| Ollama-Version | 0.40.17 | 0.40.22 |
| Thinking | xhigh | xhigh, ausdrücklich gewählt |
| Temperatur, top_p, top_k | 1,0 / 0,95 / 20 | 1,0 / 0,95 / 20 |
| min_p, presence_penalty, repeat_penalty | 0 / 0 / 1 | 0 / 0 / 1 |
| Kontext je Anfrage | 131.072 | 131.072 |
| Mini | frühere Version | übermittelt auch die tatsächlich gelieferten Denktexte im Verlauf |

Der [Ollama-Eintrag](https://ollama.com/library/qwen4:35b-a3b-dflash2-nvfp4)
und das lokale Manifest beschreiben die Variante mit DFlash2. Der Modellname
allein belegt keine tatsächlich erzielte Beschleunigung. Die Messung bindet
den vollständigen Digest, die lokale MLX-Konfiguration und den Tokenizer
aus `tokenizer-compat/tokenizer.json`. Die zulässige Ausgabe wird je Anfrage
aus den verbleibenden Kontexttokens bestimmt. Es gibt kein Token-Gesamtlimit.
Je Versuch gelten 60 Minuten, bei Mirror zusätzlich 600 Sekunden je Anfrage.

## Vergleich vorab festlegen

Der Plan prüft die frühere Zuordnung über Auftragskennung, Ablauf, Seed und
Positionskennung. Er übernimmt die Reihenfolge der 86 Referenzpositionen
aus der Abdeckungstabelle. Es gibt 25 Aufgaben und 43 passende Kombinationen
mit den Seeds 42 und 314159. Gleiche Seeds dienen der Zuordnung. Sie machen
verschiedene Modelle oder Laufzeiten nicht deterministisch vergleichbar.

| Bereich | Versuche | Woran die Ergebnisse gemessen werden |
|---|---:|---|
| Wissen | 20 | Fallrubrik, wesentliche Fehler, direkter Paarvergleich |
| Zusammenfassungen | 6 | Fallrubrik, Sachtreue, Lesbarkeit, Paarvergleich |
| LinkedIn-Beiträge | 4 | Quellenarbeit, Argumentation und Stil, Paarvergleich |
| Praktische Texte | 4 | Kalibrierung, Nutzbarkeit und Lesbarkeit, Paarvergleich |
| Coding | 30 | Bestehende Tests je Aufgabe, direkt sowie mit Mini, Pi, Mirror und Vibe |
| Loganalyse | 12 | Mini und Pi, deterministische und inhaltliche Abnahme getrennt |
| Dokumententscheidungen | 10 | Rollout und Lieferantenauswahl, einschließlich Quellenprüfung |

Für die Inhalte gelten die [gemeinsamen Bewertungsregeln](comprehensive-evaluation-v0.1.md).
Bei höchstens 34 neuen Texturteilen zunächst die Zuordnung zum Modell verdecken
und die Einzelurteile vor der Paarbewertung sichern. Dann für denselben Auftrag
und Seed beide Texte vergleichen. Bis zu 22 Quellenprüfungen der strukturierten
Berichte separat durchführen. Technische Abbrüche im Nenner behalten.
Fehlenden Texten keine fiktive Inhaltsnote geben. Beide Wiederholungen zeigen.
Je Aufgabenfamilie Abschluss, fachliche Qualität und gemessene Zeiten getrennt
berichten. Für zeitliche Direktvergleiche nur beidseitig abgeschlossene Paare
verwenden und die Zahl der ausgeschlossenen Fälle angeben.

Die beiden praktischen Fälle bleiben Kalibrierungsfälle. Die Aufgaben sind
bekannt, pro Bedingung gibt es nur zwei Wiederholungen. Unterschiedliche
Ollama-Versionen, Modellartefakte, Mini-Verläufe und Zeitpunkte begrenzen
die Aussage auf die getesteten Kombinationen. Ein kausaler Effekt allein
der Modellgeneration oder von DFlash2 lässt sich daraus nicht ableiten.

## Durchführung

1. Alle 15 Ablauftests mit installierten Programmen und simulierten Antworten
   prüfen. Echte Generierung ist in diesen Tests gesperrt.
2. Fünf eigene technische Proben mit höchstens 15 Modellanfragen prüfen.
   Ein Token zur Zählkontrolle, anschließend ein kurzer Leseauftrag je Harness.
   Jede Probe hat eine separate Ressourcen- und Abschlussprüfung. Pflicht sind
   der richtige Digest, xhigh auf dem nativen Aufruf, passende Tokenzahlen,
   je Werkzeug der echte Dateizugriff und der unveränderte Arbeitsbereich.
3. Erst nach bestandenen Prüfungen den Plan festschreiben, die bereits
   getroffene Profilentscheidung an seine Prüfsumme binden und starten.
   Vor jedem Versuch 30 Sekunden freies Ollama und normalen Speicherdruck
   prüfen. Danach nur das gebundene Modell entladen. Abbruchgrund festhalten.
4. Eine angeforderte Pause über `pause-after-cell.json` im Studienordner
   lässt den aktuellen Versuch abschließen. Beim Fortsetzen ausschließlich
   ungestartete Positionen zulassen. Rohdaten, Antworten, Freigaben und
   Laufprotokolle verbleiben lokal unter `results/agentic-studies/`.

Die fünf technischen Proben testen kurze Eingaben. Sie belegen weder volle
Speicherauslastung bei langem Verlauf noch Antwortqualität.
