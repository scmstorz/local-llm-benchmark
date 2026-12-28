# Wie viel Arbeit bleibt am Text?

**Erprobung vom 21. Dezember 2026** · Ergänzung zur praktischen Textbewertung und zu den [bisherigen Regeln](comprehensive-evaluation-v0.1.md).

Eine persönliche Empfehlung soll vorhersagen, welche Fassung der Auftraggeber für einen konkreten Zweck übernehmen würde. Die Punktzahl der bisherigen Prüfung bleibt als eigenständiger Befund erhalten. Die neue Erprobung fragt nach der gelieferten Fassung und dem Weg bis zur Verwendung.

## Vor dem Lesen

Den Zweck in einem Satz festhalten. Für eine private Lektüre darf ein sperriger Satz tolerierbar sein, für die Veröffentlichung kann derselbe Satz eine Änderung erfordern. Ebenfalls vorab klären, welche Fakten oder Aussagen unverzichtbar sind und ob ein weiterer Versuch in Frage kommt. In diesem Pilot gilt jeweils der vollständige ursprüngliche Auftrag.

## Vier getrennte Urteile

| Frage | Was wird geprüft? | Welcher Beleg wird festgehalten? |
|---|---|---|
| Ist der Text sachlich verlässlich? | Zahlen, Bezugsgruppen, Geltungsbereich, Kausalität, fehlende Messungen, eigene Zusätze | Antwortstelle, Quellenstelle, Bedeutung und nötige Korrektur |
| Erledigt er den Auftrag? | Zweck, Leser, Kernfrage, geforderte Unterscheidungen, persönliche Gedanken, Umfang | Konkreter Auftragspunkt und Textstelle, an der er erfüllt oder verfehlt wird |
| Wie gut lässt er sich lesen? | Verständliche Bezüge, flüssiges Deutsch, aussagekräftige Zwischenüberschriften, lokaler Vergleich der Zahlen | Eine hilfreiche oder störende Passage samt Wirkung und Änderungsvorschlag |
| Wie viel muss ich ändern? | Verwendbare Teile und konkrete Eingriffe bis zur Nutzung | Selbständiges Gesamturteil auf der folgenden Skala und Begründung |

Für die ersten drei Fragen gibt es jeweils vier mögliche Befunde. **Unauffällig** steht für eine erfolgte Prüfung ohne relevanten Einwand. **Lokal** beschreibt eine begrenzte Schwäche. **Wesentlich** bedeutet, dass eine Kernbehauptung, eine notwendige Anforderung oder die Verständlichkeit betroffen ist. **Offen** bedeutet ungeprüft oder strittig. Die automatische Kontrolle prüft die Struktur, die Angabe einer Quelle und das wörtliche Vorkommen der Zitate. Die Tragfähigkeit des Belegs muss inhaltlich beurteilt werden.

| Stufe | Urteil | Beobachtbarer Anker |
|---|---|---|
| 0 | Verwerfen | Für den Zweck von vorn beginnen |
| 1 | Einzelteile retten | Einzelne Fakten oder Formulierungen behalten, Aufbau neu entwerfen |
| 2 | Grundlage überarbeiten | Tragfähiges Gerüst, aber einen Argumentationsstrang oder mehrere Absätze neu schreiben |
| 3 | Punktuell korrigieren | Genau lokalisierbare Änderungen reichen aus, die Argumentation bleibt stehen |
| 4 | Direkt verwenden | Für diesen Zweck sind alle notwendigen Prüfungen erledigt und keine Korrekturen offen |

Die Stufen sind ordinal. Zur Auswertung eignen sich die Verteilung und die Zahl der Texte ab der vorher gewählten Schwelle. Ein Mittelwert der Stufen hätte keine definierte Bedeutung. Fehlende Urteile bleiben leer.

## Konfliktregel

Eine wesentliche Falschaussage schließt die unmittelbare Verwendung aus. Auch überragender Stil kann sie nicht ausgleichen. Eine falsche Zahl kann mit einem Tastendruck zu korrigieren sein. Dann ist der Fehler schwerwiegend und die nötige Änderung trotzdem klein. Beides bleibt sichtbar. Eine offene Quellenprüfung darf nie als bestanden ausgegeben werden. Ein bevorzugter Entwurf kann unbrauchbar bleiben.

## Lesetest

1. Unbeschriftete Fassungen in zufälliger, insgesamt ausgewogener Reihenfolge lesen. Pro Fassung zunächst den ungeprüften redaktionellen Eindruck festhalten. Getrennt nach der bevorzugten Fassung und der tatsächlich akzeptablen Grundlage fragen. Gleichstand, beide, keine und unentschieden zulassen.
2. Quellenbefunde mit Originalstellen zeigen, ohne Modell, Punkte oder Empfehlungen. Festhalten, welche Befunde der Leser bestätigt oder zurückweist. Die Wahl erneut treffen und Änderungen begründen. Das erste Urteil bleibt erhalten.
3. Wenn der Text wirklich gebraucht wird, die tatsächlichen Korrekturen und die aktive Bearbeitungszeit getrennt von Lesezeit und Modelllaufzeit dokumentieren. Eine geschätzte Stufe ersetzt keine gemessenen Minuten.
4. Abweichungen zwischen Codex und Leser pro Aufgabe auswerten. Besonders relevant ist ein fälschlich als fertig empfohlener Text. Auch unentschiedene Paare und Fälle mit zwei ungeeigneten Fassungen ausweisen.

Die [Validierung der Angaben](../local_llm_benchmark/text_use_review.py) und [Gegenproben](../tests/test_text_use_review.py) machen diese Trennung prüfbar. Die bisherigen acht LinkedIn-Texte dienen zur Entwicklung. Die persönlichen Urteile waren dabei bekannt. Eine Trefferquote auf diesen Beispielen wäre irreführend. Vor einem Einsatz zur Modellwahl die Regeln festlegen, dann an neuen Aufträgen mit zurückgehaltenen persönlichen Entscheidungen gegen die bisherige Punktwahl und eine feste Alternative prüfen. Verwandte Aufträge sowie alle Wiederholungen einer Quelle zusammenhalten.
