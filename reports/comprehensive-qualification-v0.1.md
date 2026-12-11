# Sechs-Profile-Anbindung: technischer Prüfstand

30. November 2026. **Die beauftragten technischen Proben sind abgeschlossen.**
Es wurden 28 Generierungen für kleine Prüfaufgaben ausgeführt, keine neuen
Antworten auf die 25 Aufgaben des Vergleichsprogramms.

Die Startprofile sind gemeinsam bestätigt: Qwen xhigh, Inkling max und Bolt
Thinking an bleiben unverändert. Neu angebunden sind Gemma, Lightning und
Ornith, jeweils mit Thinking an und ihren bisherigen Sampling-Einstellungen.
Details stehen in der [Vergleichsmethodik](../docs/comprehensive-comparison-v0.1.md).
Die bestehenden Laufkerne, Rohdaten und Qualitätsurteile wurden nicht geändert.

## Beobachtete Ergebnisse

| Modell | Kontext/Tokenzählung | Mini | Pi | Mirror | Vibe |
|---|---|---|---|---|---|
| Gemma 4 | bestanden | bestanden | bestanden | bestanden | bestanden |
| Nemotron Lightning | bestanden | bestanden | bestanden | bestanden | Werkzeugtransport bestanden; exakte Abschlussausgabe fehlgeschlagen |
| Ornith 1.5 | bestanden | bestanden | bestanden | bestanden | bestanden |

**14 von 15 vollständigen Probeverträgen bestanden. Alle zwölf Werkzeug-
Schnittstellen funktionieren im geprüften Lesezyklus.** Die drei zusätzlichen
Kontextproben erzeugten absichtlich nur ein Token; sie sind keine Textbewertung.

Lightning/Vibe las die richtige Datei, erhielt den echten Dateiwert und
beendete den Ablauf korrekt. Die Antwort übernahm jedoch einen Präfix aus der
nummerierten Werkzeuganzeige: `1→QUAL-…` statt ausschließlich `QUAL-…`.
`exact_final_nonce` bleibt deshalb ausdrücklich **false** und der Versuch
`technical_failure`. Toolresultat, Prozessende, unveränderte Arbeitsdatei,
vollständige Generierung und Cleanup sind jeweils positiv belegt. Dieser echte
Ausgabefehler wurde nicht wiederholt, repariert oder als vollständiger Erfolg
umgewertet. Er belegt weder einen defekten Werkzeugtransport noch allgemeine
Untauglichkeit für Coding oder Dokumentarbeit.

Für die zuvor geprüften Qwen-/Inkling-/Bolt-Schnittstellen bleibt der frühere
[technische Prüfstand](core-profile-live-qualification-v0.2.json) erhalten.
Der neue Binding-Code delegiert deren native und OpenAI-Anfragen unverändert
an die vorhandene Implementierung; entsprechende Offline-Vergleiche bestehen.
Die aktuelle Prüfung erzeugt keine neue Qualitätsrangfolge zwischen sechs
Modellen oder Harnesses.

## Was tatsächlich nachgewiesen wurde

Alle 28 weitergereichten Generierungsanfragen wurden einzeln geprüft:

* das bestätigte Modell und seine unveränderte Artefaktidentität;
* Thinking tatsächlich an, das vereinbarte Sampling und Seed 42;
* tatsächlich 131.072 Kontext je Anfrage, ohne Trunkierung oder Context Shift;
* Ausgabekapazität gemäß exakt gezähltem, verbleibendem Kontext; nur die drei
  ausdrücklich technischen Paritätsproben hatten ein Ein-Token-Ausgabelimit;
* Übereinstimmung von Promptzählung und gemeldeter Nutzung;
* bei CLIs ein echter Nonce-Wert aus dem Werkzeugresultat, OS-Isolation,
  unveränderte Arbeitsdateien und saubere Beendigung.

Gemmas native History-Regel und Orniths Reasoning-Kodierung sind additiv
implementiert und offline geprüft. Vorhandenes Reasoning wird gemäß Profil
behandelt, fehlendes wird nicht erfunden. Die Proben belegen keine vollständige
History-Wiedergabe durch jeden Harness, falls dieser sie selbst nicht liefert.
Ebenso sind ein vollständig gefülltes Kontextfenster, sämtliche Werkzeuge,
Kompression und Langzeitstabilität damit nicht geprüft.

## Erhaltene technische Abbrüche

Vor dem ersten Pi-Modellaufruf wurde eine relative Pfadübergabe abgewiesen.
Der Einstieg wurde separat auf absolute Pfade korrigiert; die sechs bereits
bestandenen Kontext-/Mini-Proben wurden übernommen. Ein nur vorbereiteter
Zwischenplan wurde vor jeder Ausführung nach einer Korrektur der temporären
Testpfade ersetzt; er erzeugte keine Modellanfrage und bleibt dokumentiert.

Später unterbrach der Ressourcenwächter Lightning/Vibe während einer reinen
Debug-Render-Anfrage: Ollamas Statusabfrage blieb beim Modellladen über die
bisherigen 15 Sekunden hinaus ohne Antwort. Der Modell-Worker wurde beendet;
eine Generierung war noch nicht erreicht. Das belegen die gesicherten
Anfrageartefakte zusammen mit den Serverlogs. Das war kein 60-Minuten-Timeout
für Denken oder Antwort und kein beobachteter fremder Verbraucher.

Eine getrennte, prospektive Monitor-Regel toleriert nun Status-Transportausfälle
innerhalb eines begrenzten 60-Sekunden-Fensters. Erkannte OS-/Dienstblocker oder
fremde Modelle bleiben fatal; anhaltende Statusausfälle stoppen weiterhin.
Profile, Ausgabegrenzen und 60-Minuten-Gesamtzeit je Versuch bleiben gleich.
Der eigentliche Lightning/Vibe-Ausgabefehler entstand erst im anschließenden
vollständigen Versuch und bleibt unverändert fehlgeschlagen. Ornith/Vibe wurde
danach als zuvor ungestartete Kombination separat geprüft.

Die ursprünglichen Grenzen wurden eingehalten: **28 tatsächliche Generierungen
von höchstens 45 angekündigten**. Vier ausgeführte Vorbereitungen mit insgesamt
595 eingefrorenen Ausführungsartefakten wurden erneut validiert. Auch die
11.642 alten Artefaktprüfsummen und 494+7 Quellbindungen stimmen weiterhin.
47 gezielte Offline-/Regressionstests liefen erfolgreich, mit einer erwarteten
Auslassung. Abschließend: Ollama 0.40.17, alle sechs Modell-Digests unverändert,
keine geladenen Modelle und keine bekannten Ressourcenblocker. Der zuvor
identifizierte Mnemosyn-MCP-Verbraucher wurde unter der vorhandenen Freigabe
schonend beendet; keine Dienstdatei geändert oder Verbraucher neu gestartet.

## Empfohlener nächster Schritt

Lightning/Vibe unverändert im Vergleich berücksichtigen und den Probe-
Ausgabefehler sichtbar erhalten. Technische Nutzbarkeit und exakte
Aufgabenerfüllung sollen getrennt berichtet werden, wie bei früheren Harness-
Proben. Im eigentlichen Benchmark gilt weiterhin der jeweilige Aufgabenvertrag;
die abweichende Ausgabe wird nicht pauschal für alle Aufgaben akzeptiert.

Der strikte bisherige Vorbereitungsgate verlangt 15 vollständig bestandene
Proben und verweigert daher zu Recht eine automatische Gesamtfreigabe. Es wurde
kein vollständig akzeptiertes Aggregat erfunden und kein großer Laufplan
eingefroren oder gestartet. Nach Rückmeldung wird die Unterscheidung zwischen
Schnittstellenzulassung und Probe-Ergebnis ausdrücklich vor dem großen Plan
festgehalten. Danach folgen das gemeinsame Bewertungsprotokoll und der konkrete
Plan für die verbleibenden 399 Vergleichsversuche. Die neue Monitor-Policy wird
dabei als Ausführungsbedingung ausgewiesen, auch gegenüber den 117 vorgesehenen
historischen Rohversuchen; frühere Statuswerte und Qualitätsurteile bleiben
unangetastet. Historische und neue Zeitfenster sind weiterhin getrennte Strata.
