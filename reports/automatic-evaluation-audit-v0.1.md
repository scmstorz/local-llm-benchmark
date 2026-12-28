# Wo der Prüfcode einen richtigen Beleg ablehnte

**21. Dezember 2026 · 12 Profile · 1.032 Positionen · [Daten und Einzelfalländerungen](automatic-evaluation-audit-v0.1.json)**

Unter zwei separat aufgerufenen Prüferfassungen bestehen fünf weitere Berichte die vollständige Abnahme. Vier stammen von Muse, einer von Inkling. Die ursprünglichen Urteile und die historische Rangfolge sind weiterhin abrufbar. Die Gegenrechnung war für Muse und Inkling durch bekannte Streitfälle motiviert. Sie liefert keine unabhängige Bestätigung an neuen Aufgaben.

| Aufgabenbereich | Ursprünglich | Neue Prüfung | Änderung |
|---|---:|---:|---|
| Dokumententscheidungen | 25/120 | 29/120 | Muse von 3 auf 7 von 10 |
| Loganalysen | 24/144 | 25/144 | Inkling von 6 auf 7 von 12 |
| Code | 207/360 | 207/360 | Abnahmen anhand der Protokolle bestätigt |
| Texte | 408 | 408 | Alle Punktrechnungen reproduziert |

Bei Texten zählt die Tabelle geprüfte Bewertungen. Drei leere Ausgaben sind als ungültig erfasst. Bei den übrigen Aufgaben steht der Nenner für alle vorgesehenen Versuche, einschließlich der Ausfälle. Die Spalten lassen sich nicht zu einer Gesamtnote addieren.

## Was ändert sich?

**Rollout.** Die bisherige Konfliktprüfung verlangte genau dieselbe Menge an Fundstellen wie die Referenz. Im Auftrag waren exakte Verweise auf die benutzten Belege gefordert. Es gab keine sichtbare Regel, die zusätzliche Belege verbot. Die [neue Rollout-Prüfung 1.1.0](../local_llm_benchmark/rollout_verification.py) verwendet dieselbe Regel wie die [Lieferantenprüfung 2.1.0](../docs/multi-format-verification-v0.3.md). Jeder vorgeschriebene Konflikt muss genau einmal vorkommen und seine eigenen Pflichtbelege enthalten. Zusätzliche Verweise müssen im Dossier existieren und dürfen innerhalb des Konflikts keine Duplikate sein. Ob eine Stelle tatsächlich die Aussage trägt, bleibt eine eigene Quellenprüfung.

Fünf Berichte bestehen die technische Prüfung zusätzlich. Die ergänzenden Verweise wurden für alle fünf mit den Aussagen abgeglichen. In vier Muse-Berichten stützen konkrete Tabellenzeilen und die regionalen Freigaberegeln die Begründungen. Bei Ornith steht dagegen schon für die vorläufige Tabelle der endgültige Fehlerstand von drei statt zwei. Die Quellenprüfung verhindert die Freigabe. Die offizielle [Muse-Auswertung](muse-glimmer-1.5-vs-qwen-v0.1.md) bleibt bei 3/10. Die neue Regel ergibt für Muse 7/10, Qwen 3.8 5/10 und Qwen 4 0/10. Es waren nur zwei Dokumentaufgaben mit mehreren Abläufen.

**Checkout.** Die [neue Logprüfung 5.1.0](../local_llm_benchmark/log_verification.py) übernimmt den [früher geprüften Alternativbeleg](../tasks/agentic/log-incident-analysis/checkout-pool-regression/reference/auth-counterevidence-amendment-v0.1.json). AUTH-502 belegt eine funktionierende Kundenprüfung. GATE-104 ordnet den Fehler einer unabhängigen Administrator-Anfrage zu. Zusammen belegen sie die Entkräftung der Hypothese. Keiner reicht allein. Drei Berichte bestehen diese Teilprüfung zusätzlich. Bei Lightning bleiben Belegzuordnung und Pflichtbelege fehlerhaft, bei Ornith der Umfang der behaupteten Auswirkung. Der Inkling-Bericht mit Pi besteht auch die übrigen Prüfungen.

Eine synthetische Gegenprobe zeigte einen zweiten Fehler. Bei zweimal genannter Hypothese berücksichtigte die bisherige Prüfung nur den letzten Eintrag. So konnte eine erfundene Ereigniskennung im ersten Eintrag verborgen bleiben. Jetzt muss jede Kennung existieren und mindestens ein Eintrag pro benötigter Hypothese eine vollständige zulässige Beleggruppe enthalten. Im untersuchten Bestand gab es keine solche Doppelung in den strukturell gültigen Logberichten.

## Welche Prüfungen bleiben bestehen?

- **Logs.** 112 von 120 strukturell prüfbaren Berichten trafen Hauptursache und Stand der Wiederherstellung. Zwölf verfehlten nur die zeitliche Belegkette. In einigen standen relevante Ereignisse zwar in der Belegliste, fehlten aber in der Ursachenkette. Ob bei der Systemuhr sowohl Einzelanfrage als auch aggregierte Fehlerrate zwingend in diese Kette gehören, sollte der nächste sichtbare Auftrag klären. Die bestehende Reihenfolgenprüfung bleibt bestehen.
- **Dokumente.** Bei 91 von 99 vorliegenden strukturell gültigen Berichten stimmten Entscheidung und Ausschlussgründe. Zwei der 99 Berichte sind Zwischenstände aus abgebrochenen Versuchen. Eine korrekte Kernentscheidung allein genügt im vereinbarten Verfahren nicht.
- **Code.** Es gab 332 Verifikationsprotokolle, davon 293 mit Testdaten. 210 Artefakte bestanden sowohl öffentliche als auch verdeckte Tests samt Integritätsprüfung. Ein Infrastrukturfehler und zwei Aufgabenlimits verhinderten drei vollständige Abnahmen. Die Codeprüfung beruhte auf den archivierten Ergebnissen. Kandidatencode wurde nicht erneut ausgeführt und die Tests wurden nicht auf vollständige Abdeckung aller denkbaren Implementierungsfehler geprüft.
- **Texte.** Für 360 Kurztexte wurden die Ausgaberegeln an den Originalen nachgerechnet und die Urteile gegen Schema und Bewertungsrechnung geprüft. 36 Längenüberschreitungen, fünf Bewertungen mit einem kritischen Fehler und drei leere Ausgaben lösten Punktgrenzen aus. Der Überschriftenhinweis war bei 52 Texten negativ, darunter 44 LinkedIn-Beiträge. Er ist kein allgemeiner Ausschlussgrund. Für 48 praktische Texte wurden die getrennten Urteile, Rechenregeln und Belege durch den vorhandenen Prüfer validiert. Der Sprachtest beruht auf häufigen Wörtern und erkennt keine stilistischen Mängel zuverlässig. Die Prüfung der Arithmetik bestätigt kein inhaltliches Urteil.

## Abgrenzung und Wiederholbarkeit

Die zehn Profile aus dem [Ripple-Bericht](comprehensive-comparison-with-ripple-v0.1.md) wurden mit Qwen 4 und Muse ergänzt. Alle 86 überlappenden Qwen-3.8-Datensätze waren identisch. Für Qwen 4 zählt der bereits dokumentierte Nachholversuch. Je Profil wurden dieselben 43 Kombinationen mit zwei Seeds berücksichtigt. Der Abgleich umfasste 3.606 Verweise auf gespeicherte Dateien mit Prüfsummen. Für alle 129 vorliegenden Log- und 99 Dokumentberichte ließen sich die ursprünglichen Prüfergebnisse reproduzieren. Fehlende Ausgaben erhielten kein nachträgliches Urteil. Keine neue Modellgenerierung.

Die neuen Funktionen sind explizite Offline-Varianten. Bestehende, an Prüfsummen gebundene Messpläne verwenden weiter ihre festgelegten Versionen. Vor einer neuen Messung die Prüferfassung im Plan benennen und die Regel zu zusätzlichen Belegen in die sichtbare Aufgabe aufnehmen. Die [Rollout-Tests](../tests/test_rollout_verification.py) und [Logtests](../tests/test_log_verification.py) enthalten positive und negative Gegenproben. Die Zahlen in diesem Bericht sind eine nachträgliche Auswertung derselben Antworten.
