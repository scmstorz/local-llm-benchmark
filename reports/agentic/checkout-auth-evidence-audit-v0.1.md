# Checkout-Logfall: bestätigte Lücke bei gleichwertigen Gegenbelegen

Stand: 8. Dezember 2026. **Der Verdacht bestätigt sich: Inkling/Pi wurde in
Position 188 beim Gegenbelegcheck zu streng bewertet.** Die Antwort liefert eine
sachlich ausreichende Belegkombination, die in der internen Akzeptanzliste fehlt.
Der Algorithmus führt diese Liste korrekt aus; die Referenz ist unvollständig.

Eine isoliert getestete Ergänzung macht aus 14/15 bestandenen Vertragschecks
15/15. Der eingefrorene Quellencheck dieses Berichts ist bereits bestanden;
auch Laufzeit, Abschluss und Ressourcen sind in Ordnung. Damit wäre der Bericht
unter der ergänzten Regel vollständig akzeptiert.

## Warum die Belege genügen

| Ereignis | Aussage der Originalquelle | Funktion im Gegenbeweis |
|---|---|---|
| `AUTH-500` | Abgelaufenes Token bei `/admin`, `trace_id=probe-19` | Bereits akzeptierter Beleg für die sachfremde Admin-Probe |
| `GATE-104` | 401 wegen `expired_token` bei `/admin`, ebenfalls `trace_id=probe-19` | Belegt dieselbe Admin-Probe aus Sicht des Gateways |
| `AUTH-502` | Gesunde Kundentokenprüfung, Erfolgsanteil 0,9998 | Trennt den Kundenzugang von dieser Admin-Warnung |

Die bisherige Referenz akzeptiert entweder `AUTH-500 + AUTH-502` oder
`AUTH-501 + AUTH-502`. Der untersuchte Bericht verwendet `GATE-104 + AUTH-502`.
Beide IDs stehen direkt in `rejected_hypotheses[].evidence_ids`; beide sind
zusätzlich mit ihren richtigen Quelldateien verknüpft. Es fehlt kein nur in der
Prosa genannter Pflichtbeleg.

Der sichtbare Auftrag verlangt eine ausreichende direkte Beleggruppe und
ausdrücklich keine erschöpfende Evidenzliste. Er schreibt keine bestimmte
interne Kombination vor. `GATE-104` kann hier die Funktion von `AUTH-500`
übernehmen: Der identische Trace, die Route und der Fehlergrund ordnen die
Warnung derselben sachfremden Probe zu. Zusammen mit `AUTH-502` ist die
Zurückweisung der Authentifizierungsalternative im vorliegenden Fall ausreichend.

Fundstellen:

- [Sichtbarer Auftrag, DISTRACTOR-REJECTION](../../tasks/agentic/log-incident-analysis/checkout-pool-regression/TASK-v0.5.md).
- [Auth-Ereignisse](../../tasks/agentic/log-incident-analysis/checkout-pool-regression/fixture/logs/auth.jsonl).
- [Gateway-Ereignisse](../../tasks/agentic/log-incident-analysis/checkout-pool-regression/fixture/logs/gateway-2026-09-05.log).
- [Bisher akzeptierte Gegenbeleggruppen](../../tasks/agentic/log-incident-analysis/checkout-pool-regression/reference/ground-truth-v0.5.json).

## Eng begrenzte Korrektur

Die [versionierte Ergänzung](../../tasks/agentic/log-incident-analysis/checkout-pool-regression/reference/auth-counterevidence-amendment-v0.1.json)
fügt genau eine Gruppe zu `authentication_failure` hinzu:

```json
["AUTH-502", "GATE-104"]
```

Die Ergänzung bindet die sieben maßgeblichen Originaldateien per SHA-256.
Sie ist als geprüfter Offline-Vorschlag gekennzeichnet. Die bestehende Referenz,
der Verifier 5.0.0, der sichtbare Auftrag, die Rohantworten und die eingefrorenen
Studienurteile bleiben byteidentisch. Kein bestehender Runner oder Harness wählt
diese Ergänzung automatisch.

Der [Replay-Code](../../scripts/audit_checkout_auth_evidence_v01.py) erzeugt für
die Prüfung eine temporäre Kopie des Falls und ergänzt dort ausschließlich die
eine Referenzgruppe. Er verwendet für beide Bedingungen denselben bestehenden
Verifier. Die ergänzte Bedingung ist deshalb ausdrücklich eine neue
Auswertungsbedingung; sie wird nicht als ursprüngliches Ergebnis ausgegeben.

## Effekt auf das gesamte vorhandene Logkollektiv

Alle 72 geplanten Positionen bleiben im Nenner. 71 gespeicherte Ausgaben werden
erneut geprüft, einschließlich Schema-Echos und weiterhin fehlerhafter Berichte.
Für den einen Timeout ohne Abschlussbericht entsteht kein erfundenes
Inhaltsurteil. Jede reproduzierte Baseline stimmt in sämtlichen gespeicherten
Checkentscheidungen mit dem Original überein. Die Ergänzung gilt für alle
Modelle, beide Abläufe und beide Seeds.

| Kennzahl | Eingefrorene Auswertung | Mit ergänzter Gegenbeleggruppe |
|---|---:|---:|
| Deterministisch bestandene Logversuche | 14/72 | 15/72 |
| Vollständig akzeptiert, einschließlich Quellencheck | 13/72 | 14/72 |
| Inkling: vollständig akzeptiert | 6/12 | 7/12 |
| Qwen: vollständig akzeptiert | 5/12 | 5/12 |
| Bolt: vollständig akzeptiert | 1/12 | 1/12 |
| Ornith: vollständig akzeptiert | 1/12 | 1/12 |
| Gemma: vollständig akzeptiert | 0/12 | 0/12 |
| Lightning: vollständig akzeptiert | 0/12 | 0/12 |

Genau drei Gegenbelegchecks wechseln von nicht bestanden auf bestanden:

| Position | Profil / Ablauf / Seed | Vertragschecks vorher → ergänzt | Vollständig akzeptiert danach |
|---|---|---:|---|
| 188 | Inkling max / Pi / 42 | 14/15 → 15/15 | ja |
| 190 | Lightning / Pi / 42 | 12/15 → 13/15 | nein; zwei weitere Vertragsfehler |
| 448 | Ornith / Pi / 314159 | 13/15 → 14/15 | nein; ein weiterer Vertragsfehler |

Kein anderer Check verändert sich. Quellenurteile, Transport und Laufzeiten
werden übernommen und nicht neu bewertet. Insbesondere bleibt der gesonderte
Inkling/Mini-Quellenfehler in Position 183 bestehen. Die Ergebnisse für Wissen,
Zusammenfassungen, Schreiben, Coding und Dokumententscheidungen verändern sich
durch diesen Logfall nicht.

Die [vollständige Nachrechnung als JSON](checkout-auth-evidence-audit-v0.1.json)
enthält jede Position mit beiden Bedingungen. Die
[ursprüngliche gemeinsame Auswertung](../comprehensive-comparison-assessment-v0.1.md)
bleibt als historischer Stand erhalten.

## Gezielte Gegenprüfungen

Die [neun neuen Audit-Tests](../../tests/test_checkout_auth_evidence_audit_v01.py)
prüfen die neue ausreichende Gruppe, beide bisherigen ausreichenden Gruppen
und mehrere unzureichende Varianten. Weiterhin abgewiesen werden insbesondere:

- nur `AUTH-502` oder nur `GATE-104`;
- zwei Probe-Belege ohne die gesunde Kundentokenprüfung;
- gesunde Kundentokenprüfung plus ein unpassendes Checkout-Ereignis;
- ein unbekannter Ereignisbezeichner;
- der Probe-Beleg lediglich im Begründungstext oder an anderer Stelle;
- eine falsche Quelldatei oder die Verwendung dieser Gruppe gegen die
  Datenbankalternative;
- ein Bericht, dem eine andere vorgeschriebene Unsicherheitsangabe fehlt.

Zusammen mit den 20 bestehenden v0.5-Tests bestehen 29 Tests:

```bash
python3 -B -m unittest tests.test_checkout_auth_evidence_audit_v01 tests.test_log_incident_v05
```

Originalquellen und gespeicherte Versuchsartefakte wurden vor und nach der
Nachrechnung anhand ihrer Hashes kontrolliert. Es gab keine neue
Modellgenerierung und keinen neuen Quellen-Judge-Aufruf.

## Aussagekraft und nächster Schritt

Dies ist ein bestätigter False Negative bei der Abdeckung gleichwertiger
Gegenbelege. Der Effekt ist konkret: ein zusätzlich vollständig akzeptierter
Logbericht. Die weiterhin niedrige Gesamtquote hat weitere, unverändert
bestehende Ursachen; dieser Fund erklärt sie nicht insgesamt.

Die Ergänzung wurde nach Kenntnis der Antworten entwickelt. Ihre Anwendung auf
das gesamte vorhandene Kollektiv vermeidet eine Sonderbehandlung des zuerst
gefundenen Berichts, ist aber keine unabhängige prospektive Bestätigung. Sie
belegt auch nicht die Vollständigkeit sämtlicher übriger Beleglisten.

Für einen späteren Modelllauf sollte diese Ergänzung in eine ausdrücklich
versionierte Verifier-/Fallkonfiguration übernommen und vor Generierung
festgeschrieben werden. Dieses Audit bereitet die enge Regelkorrektur samt
Tests und Folgenabschätzung vor; es aktiviert keine neue Benchmark-Runde.
