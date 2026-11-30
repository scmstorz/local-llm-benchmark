# Qwen 3.8: medium oder xhigh? Kalibrierung v0.1

Stand: 25. November 2026. Sechs abgeschlossene Hauptversuche, drei bestehende Entwicklungsaufgaben mit jeweils einem Versuch pro Einstellung. Es gibt keine statistisch belastbare Wiederholungsserie. **Vorschlag für die gemeinsame Profilentscheidung: vorläufig xhigh**, weil Qualität Vorrang hat. Das Profil ist noch nicht als neue Vorgabe übernommen.

## Ergebnisse

| Aufgabe / Ausführung | medium | xhigh | Beobachtung |
|---|---|---|---|
| Screening/Bayes, direkte Antwort | 48/100; 0:37; 1.400 generierte Tokens | 81/100; 1:18; 3.430 Tokens | xhigh rechnet richtig; medium vertauscht falsch positive und richtig negative Gesunde. |
| Async-Cache, direkte Codeantwort | 4/4 öffentliche + 8/8 verdeckte Tests; 3:50; 10.994 Tokens | Dieselben Tests bestanden; 37:47; 67.938 Tokens | Kein zusätzlicher durch Tests belegter Nutzen; xhigh braucht 9.87-mal so lange. |
| Checkout-Loganalyse, Mini-Harness | 12/15 Pflichtprüfungen; 3:32; 11.682 Tokens | 15/15 Pflichtprüfungen; 1:42; 4.555 Tokens | xhigh ist hier besser und schneller; seine freien Texte benötigen trotzdem Korrekturen. |

Zeiten in Minuten:Sekunden: kompletter aktiver Versuch einschließlich Rendern, Werkzeugen und Prüfung; vorherige 30-Sekunden-Leerlaufprüfung und anschließendes Entladen sind ausgeschlossen. Generierte Tokens enthalten Denken und Antwort. Die 100-Punkte-Wissensrubrik und die 15 Log-Pflichtprüfungen sind unterschiedliche Maße und werden nicht zusammengerechnet.

## Was qualitativ dahintersteckt

**Bayes:** Bei 10.000 Personen sind 100 krank und 9.900 gesund. 90 richtig positive und 495 falsch positive Ergebnisse ergeben 90/585 ≈ 15,4 % positive Vorhersagewahrscheinlichkeit. medium setzt dagegen 9.405 falsch Positive und 495 richtig Negative an und kommt dadurch auf ungefähr 0,95 %. Das ist ein kritischer, zusammenhängender Fehler; er wird nicht mehrfach als voneinander unabhängige Fehler gezählt. xhigh trifft die Rechnung, lässt aber unter anderem die 9.405 richtig Negativen unausgesprochen und erklärt manche Screening-Verzerrungen verkürzt. Beide Antworten bestehen die formalen Sprach-, Struktur- und Längenprüfungen.

**Coding:** Beide Lösungen bestehen den unveränderten Verifier mit 4 öffentlichen und 8 verdeckten Prüfungen; beide ändern nur die erlaubte Datei. xhigh erzeugt 67.938 Tokens und liefert erst nach rund 37½ Minuten sichtbaren Code. medium benötigt insgesamt rund vier Minuten. Das belegt gleiche Testerfüllung in diesem Fall, keine identische Wartbarkeit oder universelle Korrektheit. Die Codeprüfungen liefen ohne Netzwerk und mit schreibgeschütztem Prüfbereich im macOS-Sandbox.

**Logs:** medium benennt die Hauptursache korrekt, meldet die bestätigte Erholung aber als nur teilweise, liefert keine Maßnahmen und hängt an die abgelehnten Alternativhypothesen nicht die vollständigen geforderten Beleggruppen an. Deshalb scheitern `recovery_status`, `distractor_rejection` und `remediation`. Zusätzlich unterschätzt seine Formulierung einer Latenz-Obergrenze von 1.412 ms den tatsächlich dokumentierten Wert von 5.021 ms.

xhigh erfüllt alle 15 maschinellen Anforderungen. Die ergänzende Quellenprüfung findet dennoch zwei zeitliche Ungenauigkeiten: Die genannte 1.412-ms-Antwort liegt **18 Sekunden nach** dem Rollback; die als vorangehendes Warnsignal angeführte Warteschlange mit 41 Einträgen liegt **nach** dem ersten dokumentierten Checkout-Fehler. Ein früheres Ereignis mit 29 Wartenden wäre für die zweite Aussage passend. Außerdem verwendet die Auth-Begründung einen Admin-401 als Beleg, ohne dessen Ereignis-ID an dieser Hypothese anzuhängen. Die maschinell ausreichende andere Beleggruppe erkennt dieses zusätzliche Zuordnungsproblem nicht. Hauptdiagnose und strukturierte Ereignisfolge bleiben richtig. **15/15 heißt hier keine vollständige Sachtreue des Gesamttextes.**

Die zusätzliche Unsicherheit über den exakten Erholungszeitpunkt ist bei beiden Berichten vertretbar: Der genaue Übergang bleibt unbekannt, obwohl bis zur letzten Beobachtung vollständige Erholung bestätigt ist.

## Bedingungen und Aussagegrenzen

- Modell `qwen3.8:27b-mlx`, Digest `5642e97495e1a088883805981563dcdc4a040c2f53388b7a41d1f24d3622cf7e`; Ollama 0.40.17, MLX/NVFP4, Renderer qwen3.8, Parser qwen3.5.
- Gleiche Aufgaben und Sampling-Werte: Temperatur 1,0; top_p 0,95; top_k 20; min_p 0; presence_penalty 0; repeat_penalty 1; Seed 42. Nur der Reasoning-Modus unterscheidet sich. Die dadurch gerenderten Steueranweisungen und Eingabe-Tokenzahlen sind verschieden.
- 131.072 Kontext-Tokens je Anfrage; maximal der exakt verbleibende Kontext für Denken und Antwort. Kein pauschales 32.768-Ausgabelimit und kein Token-Gesamtlimit. 60 Minuten Sicherheitsgrenze je vollständigem Versuch.
- Alle 18 Hauptanfragen enden regulär, ohne Timeout oder gemeldete Fremdlast. Zusammen 43.612 Eingabe- und 99.999 generierte Tokens; 48:47 aktive Versuchszeit. Keine Pflicht, das Zeitbudget auszuschöpfen.
- Exakter Tokenizer-Abgleich und tatsächlich konfigurierter Kontext sind geprüft. Die größte Eingabe hat nur 4.034 Tokens. Die beobachteten Speicher-Snapshots sind kein Beweis, dass ein vollständig gefülltes 131.072-Fenster in jedem Harness funktioniert.
- Drei Entwicklungsfälle und ein Seed erlauben keine belastbare allgemeine Rangfolge. Keine frische Leistungsmessung mit Pi, Mirror oder Vibe; hier wurden direkte Antworten und Mini untersucht.
- Wissensurteile stammen vom aktuellen Agenten nach bestehender Rubrik. Zufällige Kandidatenkennungen wurden vor der Zuordnung bewertet; Profilmenge und Reihenfolge waren bekannt. Die Log-Pflichtergebnisse waren vor Abschluss der ergänzenden Textprüfung bereits bekannt. Deshalb kein unabhängiger vollständig verblindeter Judge. Die genaue Serving-Modellkennung des Judges ist nicht verfügbar; kein bezahlter externer Judge.
- Einzelurteile wurden vor Lesen der jeweiligen Zuordnungsdatei eingefroren und danach nicht geändert. Die bekannte Vorinformation bleibt als Einschränkung dokumentiert.

## Unterbrechung und Erhaltung der Evidenz

Im ursprünglichen Durchgang bestanden beide Ein-Token-Technikproben. Der erste eigentliche medium-Bayes-Versuch wurde nach 26,55 Sekunden gestoppt, weil zusätzlich ein Embedding-Modell erschien. Keine fertige Antwort, keine Qualitätswertung. Der genaue auslösende Verbraucher ist nicht nachgewiesen.

Nach Beendigung weiterer möglicher Verbraucher wurde **ein separater Wiederanlauf vorab festgelegt**: dieselben sechs Aufgaben/Einstellungen, Wiederverwendung der beiden bestandenen Technikproben, keine nachträgliche Auswahl nach Antwortqualität. Ursprünglicher Durchgang und neuer Durchgang bleiben getrennt und unverändert. Insgesamt 21 Generierungsversuche: 18 Hauptanfragen, zwei vollständige Ein-Token-Proben und eine abgebrochene Anfrage mit unbekanntem Tokenverbrauch. 100.001 generierte Tokens sind für die vollständigen Anfragen bekannt; der abgebrochene Anteil kommt unbekannt hinzu. Die deklarierte Obergrenze nach der Infrastrukturkorrektur lag bei 39 Versuchen, einer mehr als ursprünglich maximal 38.

303 eingefrorene Quellenbindungen, 368 Artefakte des abgeschlossenen Wiederanlaufs, 75 ursprüngliche Artefakte sowie 112 geschützte historische Dateien wurden unverändert nachgewiesen. Alle sechs Versuche entluden das Modell. Bei der abschließenden Prüfung war Ollama leer. Vier vorübergehend gestoppte lokale Verbraucherdienste bleiben gestoppt; keine Dienstdatei wurde verändert.

## Folgerung für den nächsten Vergleich

Für **Qualität zuerst** spricht dieser kleine Test für **xhigh als vorläufiges einheitliches Qwen-Startprofil**. Der Coding-Ausreißer zeigt zugleich das erhebliche Laufzeitrisiko, besonders bei mehreren Modellaufrufen in einem größeren Harness. Auch eine explizite Regel mit medium für Coding wäre diskutierbar; sie müsste gemeinsam **vor** dem großen Lauf festgelegt werden. Aus diesem einen Coding-Fall wird keine automatische Umschaltung abgeleitet.

Zunächst Profilentscheidung mit dem Nutzer, danach begrenzte modellbezogene Qualifikation für Bolt und Inkling und echte Profilweitergabe durch die Harnesses. Der geplante Vergleich mit 123 Aufgaben-/System-Kombinationen hat noch nicht begonnen. Quellen- und Schlussfolgerungsprüfer für den Schreibworkflow bleiben zurückgestellt.

## Nachweise

- Maschinenlesbare Zusammenfassung: [qwen38-reasoning-calibration-v0.1.json](qwen38-reasoning-calibration-v0.1.json).
- Studie `recovery-20261125T174552Z`, Plan-SHA256 `262ec6a530e4c59bc765676274d6c2788af2f7c316f238cb8d1a560180d6ec66`.
- Wissen medium: `run-20261125T174730Z-d85248cb`; xhigh: `run-20261125T174838Z-5f385cd7`.
- Coding medium: `coding-run-20261125T182845Z-e32fad85`; xhigh: `coding-run-20261125T175027Z-97268de2`.
- Logs medium: `mini-log-v05-run-20261125T183306Z-a37bd5f2`; xhigh: `mini-log-v05-run-20261125T183709Z-0898269c`.

Private vollständige Evidenz liegt unter `results/agentic-dry-runs/qwen-reasoning-calibration-v0.1/recovery-20261125T174552Z/`: `plan.json`, `execution-frozen.json`, `evaluation/integrity-validation.json`, Wissensrubriken und eingefrorene Urteile in `evaluation/knowledge/`, Quellenprüfungen und Offenlegung der Vorinformation in `evaluation/logs/`, finale Berichte/Verifier/Anfragen unter `trials/`. Rohantworten, Denktexte und private Verbraucheraufzeichnungen bleiben lokal.
