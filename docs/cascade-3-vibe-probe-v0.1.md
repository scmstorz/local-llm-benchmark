# Cascade 3 · technische Vorprüfung am 25. Dezember 2026

[Ursprünglicher Prüfplan](cascade-3-suite-v0.1.md) · [Prüfung der gespeicherten Befunde](../local_llm_benchmark/cascade_probe_review.py)

Alle 15 Ablauftests mit simulierten Antworten bestanden. Der technische
Lauf endete an der fünften Probe. Elf echte Modellaufrufe und noch kein
Versuch mit einer Benchmarkaufgabe.

| Probe | Aufrufe | Strenge Prüfung | Werkzeugnachweis |
|---|---:|---|---|
| Tokenzählung | 1 | bestanden | entfällt |
| Mini | 2 | bestanden | gelesen, abgeschlossen |
| Pi | 3 | bestanden | gelesen, Prüfwert exakt |
| Mirror | 2 | bestanden | gelesen, Prüfwert exakt |
| Vibe | 3 | fehlgeschlagen | zweimal gelesen, Ausgabeformat falsch |

Die Datei enthielt eine einzelne Zeile mit einem zufällig gewählten
Prüfwert. Der Auftrag verlangte ausschließlich diesen Wert. Das Werkzeug
`read_file` von Vibe versah die Zeile in beiden Rückgaben mit dem Präfix
`1→`. Cascade übernahm es und setzte einen Markdown-Codeblock um die Zeile.
Die strenge Kontrolle `exact_final_nonce` schlug fehl. Das Arbeitsverzeichnis
blieb unverändert, Vibe beendete sich regulär und die Ressourcenprüfung
bestand. Alle elf Tokenzählungen stimmten mit Ollama überein.

Der [frühere Mistral-Vergleich](mistral-suite-v0.1.md) dokumentiert einen
ähnlichen Fall mit demselben Zeilenpräfix. Bei Cascade kam der Codeblock
hinzu. Der Prüfwert in der Antwort zeigt, dass der Transport bis zum
Werkzeug und zurück funktionierte. Er sagt nichts darüber aus, ob der
Harness die sechs eigentlichen Coding-Aufgabenversuche erfolgreich lösen
wird. Die ursprüngliche strenge Prüfung bleibt fehlgeschlagen.

Prüfplan-SHA256 `c054a3b320b127f06755f8e75a6275d0ec6a5a2f40749abd975fbfdea689bc26`. Der gespeicherte Lauf wird für die
Kontrolle ausschließlich gelesen. Weder der Prüfwert noch ein
Antwortbestandteil wird für die Auswertung entfernt.
