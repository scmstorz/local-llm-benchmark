# Ripple auf Ollama 0.40.22

13. Dezember 2026 · [Vorheriger Versuch](ripple-technical-qualification-v0.1.md) · [Messbedingungen](../docs/ripple-suite-v0.1.md)

**Ripple hat alle fünf technischen Proben bestanden.** Die gleiche Variante
`ripple-preview:65b` (MLX/NVFP4) ließ sich auf dem 64-GiB-Mac fünfmal laden
und nach jeder Probe vollständig entladen. Die vier Harnesses lasen jeweils
eine Datei und lieferten den vorab unbekannten Wert exakt zurück.

| Probe | Modellaufrufe | Sekunden einschließlich Laden |
|---|---:|---:|
| Tokenzählung | 1 | 14,9 |
| Mini | 2 | 17,2 |
| Pi | 2 | 17,7 |
| Mirror | 2 | 34,5 |
| Vibe | 2 | 58,7 |

Die gesamte Prüfung einschließlich fünf separater 30-Sekunden-Vorkontrollen
dauerte knapp fünf Minuten. Bei allen neun Aufrufen bestätigte Ollama 131.072
Kontexttokens. Der lokale Tokenizer zählte in allen neun Fällen exakt so viele
Eingabetokens wie Ollama. Die längste Eingabe hatte 4.052 Tokens, die längste
Kombination aus Eingabe und Ausgabe 4.067. Keine Antwort enthielt einen separaten
Denktext. Bei dieser Probe ließ sich die Übergabe eines tatsächlich erzeugten
Denktextes daher nur mit simulierten Antworten testen.

## Speicher

Alle 24 Überwachungsmessungen zeigten normalen Speicherdruck. Die größte von
Ollama gemeldete Modellbelegung betrug 44,17 GiB. Systemweit stieg die
Swap-Belegung von 1,62 MiB auf maximal rund 2,74 GiB. Beim letzten Messpunkt
lag sie bei 2,73 GiB. Der Beitrag einzelner Prozesse ist daraus nicht ablesbar.

Der deutlich geringere Swap-Höchststand gegenüber dem 9. Dezember fällt mit
einer wesentlich niedrigeren Ausgangsbelegung zusammen. Ein Vorteil der neuen
Ollama-Version lässt sich daraus nicht ableiten. Die Proben belegen die Funktion
mit kurzen Eingaben. Lange Aufgaben mit vielen Werkzeugaufrufen können mehr
Speicher erfordern.

## Nachweise

189 gebundene Quelldateien und 188 Ausführungsartefakte wurden geprüft. Die
technischen Proben gehen in keine Leistungsbewertung ein. Der anschließende
Test der 15 Aufgabenabläufe arbeitete mit simulierten Antworten.

| Gegenstand | SHA-256 |
|---|---|
| Modell | `0e919750fcf07a5105d7655097b031002d6456ec2d29cebc9b54d24dd92c53f5` |
| Technischer Plan | `762891d06ec527a7e89fc93abe0ed801d56b18cd912f422a14b8a62ccbb802ce` |
