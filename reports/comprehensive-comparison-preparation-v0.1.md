# Sechs-Modelle-Vergleich: vorbereitete Abdeckung und Anrechnung

Stand: 30. November 2026. **Noch keine neuen Modellantworten erzeugt.**

Der abgeschlossene Drei-Modelle-Basislauf und seine Auswertung wurden zuerst
als geprüfter öffentlicher Snapshot veröffentlicht:
[ee730ee](https://github.com/scmstorz/local-llm-benchmark/commit/ee730ee0781f197ad0db9715b2f46bfcd54555be).
524 öffentliche Tests, elf erwartete Auslassungen; Remote-Commit und drei
zentrale Dateien aus dem veröffentlichten Commit nach dem Push geprüft.
Private Forschungs- und Bewertungshistorie wurde nicht veröffentlicht.

Danach wurde das gemeinsame Vergleichsprogramm vorbereitet: **alle sechs
Kandidaten, 25 Aufgaben, 43 passende Aufgaben-/Ablauf-Kombinationen je Modell,
zwei Wiederholungen, insgesamt 516 Plätze.** Davon lassen sich 117 vorhandene
Rohversuche übernehmen; 399 Plätze brauchen neue Versuche.

| Modell | Geplante Plätze | Vorhandene Rohversuche anrechenbar | Neue Versuche nötig |
|---|---:|---:|---:|
| Qwen 3.8 xhigh | 86 | 40 | 46 |
| Gemma 4 Thinking | 86 | 0 | 86 |
| Inkling 2 Mini max | 86 | 39 | 47 |
| Nemotron Bolt Thinking | 86 | 38 | 48 |
| Nemotron Lightning Thinking | 86 | 0 | 86 |
| Ornith 1.5 Thinking | 86 | 0 | 86 |
| **Gesamt** | **516** | **117** | **399** |

**Anrechenbar bedeutet nicht erfolgreich:** Die 117 umfassen 112 reguläre
Abschlüsse, zwei ganze Versuchs-Timeouts, ein natives Mirror-Anfragelimit und
zwei Infrastrukturfehler. Auch reguläre Abschlüsse können inhaltlich falsch
sein. Es wurde kein alter Qualitätswert in die neue Kohorte importiert.

Die fünf früheren Eigentümerpausen und eine Ressourcenunterbrechung bleiben
separat erhalten. Sechs neue, ausdrücklich zu planende Versuche für diese
Plätze sind in den 399 enthalten. Die alten Zellen werden nicht überschrieben
oder still wiederholt. Die erste Runde hat 141 offene Plätze; die zweite mit
Seed 314159 hat 258. Das sind Versuchszahlen, keine Zahl einzelner Modellanfragen
und keine Laufzeitprognose.

Die 23 Basisaufgaben bleiben unverändert. Die beiden ergänzten praktischen
Dokument-/Textaufgaben bleiben bekanntes Kalibrierungsmaterial und werden als
eigener Auswertungsblock geführt. Frühere Stärken Gemmas werden damit erneut
unter gemeinsamen Bedingungen untersucht; sie sind noch kein Ergebnis dieses
neuen Programms.

Für die Anrechnung wurden neun eingefrorene Ausführungsepochen mit 11.642
Artefaktprüfsummen sowie 494 ursprüngliche und sieben ergänzende Quellbindungen
erneut geprüft. Die installierten Pi-/Mirror-/Vibe-Identitäten sind identisch.
Zusätzlich geprüft: 24 praktische Pilotantworten mit 464 eingefrorenen
Einheitsartefakten, die sechs Qwen-Kalibrierungsversuche mit 368 eingefrorenen
Artefakten sowie die Metadaten von 40 eindeutigen älteren Basisdatensätzen und
24 älteren Bestätigungs-Laufdatensätzen. Weitere 22 vorhandene Laufpläne sind
mit ihrem Ausschlussgrund inventarisiert. Bei den alten Basis-/Bestätigungs-
datensätzen genügt die abweichende Runtime zum Ausschluss; ihre sämtlichen
Rohartefakte wurden hierfür nicht nochmals vollständig validiert.

Die alten praktischen Antworten sind wegen 65.536 Kontext, 32.768 festem
Ausgabelimit und 30 Minuten Sicherheitsgrenze nicht anrechenbar; der erste
Pilot verwendete zusätzlich Ollama 0.40.5. Die Qwen-Kalibrierung ersetzt keine
zweite Wiederholung. Andere Schreibworkflow-Aufgaben und technische Nonce-
Proben sind keine dieser 25 Aufgaben.

Die gespeicherten aktuellen Metadaten bestätigen Ollama 0.40.17, unveränderte
Modellartefakte und einen vor/nach der Prüfung leeren Backend. Keine Generierung,
Modellladung/-entladung, Verbraucherstopps oder Bearbeitung alter Messdaten.

**Als Nächstes:** Startprofile gemeinsam festlegen, neue Controller-/Adapter-
Anbindung offline prüfen und Gemma/Lightning/Ornith technisch qualifizieren.
Orniths Thinking-Steuerung ist durch die Metadaten allein ausdrücklich nicht
nachgewiesen. Vor dem großen Lauf folgen der ausführbare Laufplan und das
einheitliche Bewertungsprotokoll. Grenzen bleiben 131.072 Kontext je Anfrage,
60 Minuten je Versuch und kein aggregiertes Tokenlimit. Alte und neue Epochen
werden für Zeitvergleiche getrennt kenntlich gemacht.

Details: [Methodik](../docs/comprehensive-comparison-v0.1.md).
