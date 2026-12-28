# Schach · Warum dieser Zug?

Eigenständige Entwicklungsprobe mit [sechs Fragen](cases.json) aus drei Familien. Der [Ergebnisbericht](../../../reports/chess-harness-pilot-v0.1.md) ordnet die Beispiele ein. Die reguläre LLM-Suite bleibt unverändert.

## Selbst ausführen

Python ab 3.11 mit dem optionalen Paket `chess==1.11.2`, Stockfish 18 im Suchpfad. Die folgenden Befehle gelten ab dem Stamm des Benchmarks.

```sh
python3 -m pip install 'chess==1.11.2'
python3 -m local_llm_benchmark.chess_harness \
  --cases tasks/chess/v0.1/cases.json \
  --output results/agentic-studies/chess-demo
python3 -m local_llm_benchmark.chess_view results/agentic-studies/chess-demo
python3 -m local_llm_benchmark.chess_lesson results/agentic-studies/chess-demo
```

Zum Lernen `Lektion.html` lokal öffnen. Pro Schritt gibt es eine Frage. Ein Feld auf dem Brett wählen oder mit „Zeig es mir“ direkt zur Erklärung springen. Die Reihenfolge beginnt mit zwei fast gleichen Springerstellungen. Oben rechts kann man auch direkt eine Lektion wählen.

Für den Methodenvergleich `Brett.html` öffnen. `Antworten.md` enthält die Texte, Zugfolgen und Suchtabelle. Der Harness legt den Zielordner neu an. Für eine neue Messung einen freien Namen wählen. Beide Ansichten lassen sich aus den JSON-Dateien erneut erzeugen und funktionieren offline.

Die [Lerntexte](lessons.json) hat Codex für diese sechs Entwicklungsfälle geschrieben. Der [Generator](../../../local_llm_benchmark/chess_lesson.py) spielt die gespeicherten Varianten nach und ordnet die Fragen und Antworten ihren Brettstellungen zu. Er bricht ab, wenn eine benötigte Variante fehlt. Die Texte sind keine Messwerte des Harness. Die geführte Ansicht ist auf den vollständigen Sechserlauf zugeschnitten.

Eine einzelne Stellung lässt sich mit FEN und zwei legalen Zügen prüfen.

```sh
python3 -m local_llm_benchmark.chess_harness \
  --fen 'r2qk1nr/ppp1ppbp/3p2p1/3P4/2PnP1b1/2N2N2/PP3PPP/R1BQKB1R w KQkq - 1 7' \
  --focus Nxd4 --alternative Be2 \
  --output results/agentic-studies/chess-one
python3 -m local_llm_benchmark.chess_view results/agentic-studies/chess-one
```

## Umfang

- In JSON sind `id`, `question`, `focus`, `alternative` und entweder `moves` ab der Grundstellung oder `fen` nötig. Bei beidem muss die Stellung einschließlich Zugzählern übereinstimmen. Die beiden Zugfelder steuern die Analyse. Das Fragefeld erscheint in der Darstellung. Es gibt keine freie Sprachinterpretation.
- [Brettprüfung](../../../local_llm_benchmark/chess_evidence.py) und [Erklärung](../../../local_llm_benchmark/chess_harness.py) verfolgen die Wirkung einer geräumten Diagonale, zweier Rochaden und bestimmter Flügelbauernzüge. Unbekannte Muster erhalten Beispielvarianten mit einer ausdrücklichen Wissensgrenze. Je Kandidat 900.000 Knoten, je Zusatzfrage 350.000. Die Zahlen in den Ergebnisdateien sind aus Sicht der ziehenden Seite.
- Die [Ansicht](../../../local_llm_benchmark/chess_view.py) spielt alle gezeigten Züge und Engine-Varianten nach. Sie zeigt mögliche Folgen, keine vollständigen Beweise. Pfeile können auch einen Plan über mehrere Züge markieren.
- Optional lädt `--study` im Harness die lokal gesicherte `comparison.json` aus Schritt 2 samt benachbarter `analysis/facts.json`. Nur für die genaue Stellung und das Zugpaar des zuvor bestätigten Materialmotivs werden die elf Linien noch einmal nachgespielt und gezählt. Der Grundlauf ist davon unabhängig.
- Der optionale [Referenzlauf](../../../scripts/chess_coach_reference.py) benötigt einen vertrauenswürdigen lokalen Checkout des zugrunde gelegten Coach-Commits. Er verwendet den vorhandenen Regelfall ohne Modell, eine SQLite-Datenbank im Arbeitsspeicher und keine private Buchdatenbank. Aufruf mit `--coach PFAD --cases tasks/chess/v0.1/cases.json --output NEUER_ORDNER`. Diesen Ergebnisordner der Ansicht mit `--coach` übergeben. Erklärungszeiten schließen Programmstart und HTML-Erzeugung aus.
- Die Offline-Tests laufen mit `python3 -m unittest discover -s tests -p test_chess_harness.py`. Ohne optionales Paket werden die Schachtests übersprungen.

Die frühere [QUEEN-Probe](../../../reports/chess-queen-pilot-v0.1.md) verglich Standardfragen und gezielte Rückfragen. Hier sind beide Züge vorgegeben und die Antworten bestehen aus prüfbaren deutschen Satzbausteinen. Alle sechs Fälle wurden zur Entwicklung verwendet.
