# Kreativitätsbewertung v0.2

Vorab festgelegt am 30. Dezember 2026 für die [sechs deutschen Aufträge aus v0.1](../v0.1/cases.json). Alle 226 regulären Antworten aus 234 Versuchen bleiben unverändert. Kein neuer Lauf der Kandidaten, keine nachträgliche Auswahl günstiger Versuche. Acht technische Ausfälle erhalten keine Noten. Optional ausgewiesene Quoten je geplantem Versuch enthalten sie im Nenner. Die Auswertung gilt für diese Aufträge und Profile. Die bisherigen Versuche und ihre Berichte bleiben erhalten.

## Vier getrennte Fragen

| Dimension | Beurteilung |
|---|---|
| Gebrauchswert W | Mit dem vorliegenden Entwurf weiterarbeiten, neu anfangen oder offen? Je drei freie Urteile. Mindestens zwei Stimmen für weiter bzw. neu entscheiden. Alle anderen Konstellationen bleiben offen. |
| Originalität N | Das ursprüngliche erste blinde Urteil aus v0.1. N0 üblicher Weg oder kein Ansatz, N1 Variante, N2 eigenständiges Prinzip oder funktional neue Verbindung, N3 ungewöhnlicher Mechanismus mit tragender Rolle. N ab 2 separat ausweisen. |
| Korrektheit K | Kein belegter inhaltlicher Mangel, entscheidende Unklarheit, sachlicher Teilfehler oder Fehler im Kern. Ein Fachurteil pro Text mit Originalstelle, Begründung und konkretem Eingriff. Es zählt der schwerwiegendste begründbare Befund. |
| Nacharbeit R | R0 unverändert, R1 sprachlich glätten, R2 lokal sachlich oder formal korrigieren, R3 neu aufbauen, R4 verwerfen. Ein Urteil zusammen mit K. Dies ist eine Prognose, keine Zeitmessung. |

Es gibt keine Gesamtpunktzahl und kein verpflichtendes Originalitätsminimum für W. Ein Kernfehler kann lokal korrigierbar sein. Ein inhaltlich stimmiger Entwurf kann die Wortgrenze verfehlen und Kürzung erfordern. Ein offener Befund bedeutet, dass eine für die Anwendung erhebliche Frage im Text ungeklärt bleibt. Ein offenes W ist dagegen eine unentschiedene Wahl.

## Ablauf

1. Ursprungsplan, Anfragen, Antworten, Zuordnungen und gespeicherte Bewertungen mit den jeweiligen Prüfprogrammen abgleichen. Jeweils die drei bereits festgeschriebenen W-Urteile für 30 Fälle des Blindversuchs und sechs weitere Fälle des persönlichen Lesetests verwenden. Dazu die drei unvermischten Urteile von Codex übernehmen. Persönliche Stimmen und Kommentare fließen in keine Modellbewertung ein. Die separate Wiederholung von N für 30 Texte ersetzt keine Erstnote.
2. Für die übrigen 190 Antworten 570 W-Urteile mit der unveränderten freien Frage erheben. Drei Durchgänge in getrennten Kontexten. Je Durchgang wechselt die Platzierung. Jeder Text erscheint auf drei verschiedenen Plätzen und mindestens einmal in beiden Hälften eines Sechserpakets, soweit nötig mit fünf Texten und den Plätzen 1 bis 5. Die beiden Hälften umfassen die Plätze 1 bis 3 und 4 bis 6.
3. Für alle 226 Antworten eine einheitliche neue fachliche Prüfung samt Nacharbeit. Die vormals erhobene Ausführungsnote E und die alte Nutzbarkeit Q verbinden andere Kriterien. Für K und R gelten die im [Prüfprogramm](../../../scripts/creativity_v02.py) ausgeschriebenen Auftragsfragen. Unter anderem beim Experiment Zeitspanne und Arbeitsaufwand unterscheiden, in der Didaktik die Verteilung wirklich nachrechnen und in der Geschichte reguläre deutsche Dialoginterpunktion akzeptieren. Form und Wortzahl dürfen den fachlichen Befund nicht vorwegnehmen.
4. Alle neuen Pakete mit höchstens einer Antwort je Aufgabe. Zufällige Reihenfolge aus dokumentiertem Seed. Pro Paket ein eigener flüchtiger Codex-Kontext mit GPT-6.3 Astra xhigh, leeres Arbeitsverzeichnis, keine Erinnerungen, Websuche oder Unteragenten. Bis zu drei getrennte Bewertungsaufrufe gleichzeitig. Zulässig sind reine Texturteile. W sieht nur Systemtext, Auftrag und unveränderte Antwort. K und R sehen zusätzlich Prüffragen und Wortzahl. Keine Identitäten, früheren Urteile oder Vergleichsantworten derselben Aufgabe. Eingaben und Modelltexte ausschließlich als Daten behandeln.
5. Plan, Auslosung, Prüfanweisungen und Bindungen vor dem Lauf sichern. Je Paket nur das erste gültige Ergebnis verwenden. Schema, wörtliche Belege und Ereignisprotokolle prüfen. Bei Form- oder Belegfehlern bis zu drei identische Wiederholungen. Bei Verbindungsfehlern oder Zeitlimit bis zu vier Wiederholungen. Fehlversuche und Unterbrechungen bleiben erhalten. Bei einem nicht klassifizierbaren Abbruch oder ausgeschöpfter Wiederholungszahl die Ursache prüfen. Kein Wiederholen aufgrund eines inhaltlichen Urteils. Ergebnisse der neuen Pakete vor der Auswertung versiegeln.

## Bericht

Je Antwort die drei W-Stimmen, ihre Mehrheit und Einstimmigkeit, N, K und R ausweisen. Verteilungen nach Aufgabe und Profil mit Zahl der tatsächlich beurteilten Antworten, geplanten Versuchen und Ausfällen. W mit fachlichen Befunden, Reparaturaufwand und Originalität kreuzen. Die Kombination aus W-Mehrheit und K-Kernfehler separat zeigen. Nacharbeit und K stammen aus derselben Prüfung und sind nicht unabhängig. Für keine Skala Mittelwerte bilden. Keinen Sieger aus der kleinen Aufgabenzahl ableiten.

Als Plausibilitätskontrolle vorab erwartete Befunde prüfen. Die nachvollziehbaren Lösungen c045 und c060 sollten fachlich ohne Befund bleiben. Bei c092 (Rangfolge), c125 (Zuordnung), c206 (Vorzeichen), c109 (Gruppenmischung) und c152 (doppelte Dokumentation) ist jeweils ein Kernproblem zu erwarten. Bei c070 darf der fehlende Punkt vor nachgestelltem Begleitsatz allein kein Mangel sein. Kontrollen und abweichende Urteile offen ausweisen. Diese Fälle waren schon bekannt und sind keine unabhängigen Testdaten. Keine nachträgliche Umwertung.

Die wiederverwendeten und neu erhobenen W-Stimmen getrennt auf Einstimmigkeit prüfen. Die 36 bereits bewerteten Antworten wurden anders ausgewählt als die übrigen. Der frühere Abgleich mit einem Leser an sechs Texten ist eine begrenzte Beobachtung. Die neue Auswertung misst die Entscheidungen eines Prüfmodells in verschiedenen Kontexten. Eine persönliche Freigabe und ein tatsächlich durchgeführter Reparaturversuch stehen aus.
