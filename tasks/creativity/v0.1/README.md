# Wie oft liefert ein lokales Modell eine brauchbare, eigenständige Idee?

Deutscher Entwicklungstest v0.1 · 29. Dezember 2026

[Aufträge mit Prüfkriterien und Vergleichsideen](cases.json) · [13 Profile](../../../models/creativity-v0.1.json) · [Kontrolltexte](controls.json) · [zusätzliche positive Kontrolle](transfer-control.json)

## Sechs Aufgaben

| Kürzel | Auftrag | Gestaltungsfreiheit | Wörter bis |
|---|---|---|---:|
| regen | 30 nasse Schirme in Selbstbedienung zurückgeben | Verfahren der Zuordnung | 200 |
| buch | Zusätzliche Buchverkäufe am Dienstagnachmittag | Kaufanlass und lokaler Versuch | 200 |
| these | Erklären, warum schnellere Entwürfe mit gleichbleibendem Durchsatz vereinbar sind | These, Szene und unterscheidbare Folgerung | 180 |
| simpson | Die Umkehr einer Rangfolge verständlich machen | Szene und didaktischer Zugang bei festen Zahlen | 210 |
| labor | KI beim Schreiben von Arbeitsanleitungen testen | Zuteilung, Messung und Schlussregel unter Ressourcenknappheit | 230 |
| fund | Im Fundbüro einer früheren Handlung einen neuen Sinn geben | Figuren, Handlung, Hinweise und Auflösung | 250 |

Die Idee stammt von [Zhou et al., CreativitySuite, v1](https://arxiv.org/abs/2612.44378v1).
Wir übernehmen die Trennung von Qualität und Neuheit, den Vergleich mit typischen Lösungsfamilien
und die aufgabenspezifischen Prüffragen. Alle sechs Aufgaben, Texte und Schwellen sind eigene
Entwicklungen. Die Ergebnisse sind mit den Zahlen im Paper nicht direkt vergleichbar.
Den kreativen Spielraum beschreiben wir im Voraus qualitativ. Er ist eine Eigenschaft des Auftrags.
Für unterschiedliche Spielräume gibt es hier weder eine Zahl noch einen experimentellen Vergleich.

## Versuchsplan

Die 13 Profile lösen jeden Auftrag dreimal mit den Seeds 42, 314159 und 271828.
Das ergibt 234 Gelegenheiten. Der erste Seed wird auch als erster Versuch separat erfasst.
Jede Anfrage startet ohne Gesprächsverlauf oder Werkzeuge, direkt auf dem lokalen Ollama.
Nur der gemeinsame Systemtext, der Auftrag und die Wortgrenze gehen an das Modell.
Ministral erhält davor seinen bisherigen Herstellertext. Das Programm trennt dessen
markierten Denkabschnitt ab. Die sichtbare Antwort bleibt ansonsten unverändert.
Je Modell entsprechen Paket, Sampling, Reasoning und Kontext den bisherigen direkten
Messungen. Die Referenzzelle und der Hash des damaligen Plans stehen je Profil im Register.
Die frühere Ollama-Version kann abweichen. Die aktuelle Version und Modellmetadaten
werden für den gesamten Lauf festgeschrieben. Ornith und Flint verwenden den schon
erprobten booleschen Schalter ohne veröffentlichte Werteliste.

131.072 Kontexttokens je Anfrage, bei Flint 262.144. Das Modell kann den freien Kontext
ausschöpfen. Kein gleitendes Fenster, keine Kürzung, kein zusätzliches Tokenbudget.
60 Minuten je Versuch einschließlich Laden und Schlafzeit. Die Wortzahl ist eine
schriftliche Anforderung und kein Abschneiden während der Generierung.
Zufällige Reihenfolge mit festem Seed 261244378, nach Modell geblockt, dann nach Seed,
innerhalb jedes Blocks wechselnde Aufgabenfolge. Damit sparen wir Modellwechsel. Zeitliche
Störungen können ein Modell stärker betreffen. Die Profile unterscheiden sich im Sampling.
Variantenvielfalt ist daher eine Aussage über das ganze Profil.

## Was als Treffer zählt

Hauptbefund je Modell ist die Zahl der Versuche mit **Q ≥ 2 und N ≥ 2** unter allen 18.
Ausfälle bleiben im Nenner und erhalten keine erfundenen Einzelnoten. Berichtet werden
zusätzlich die Einzelverteilungen, technische Ausfälle, Wartezeit und pro Aufgabe die
Zahl gemeinsamer Treffer unter den drei Versuchen. Sekunden messen den vollständigen
Versuch einschließlich möglicher Ladezeit, ohne Warten auf freie Ressourcen oder Nacharbeit.

| Stufe | Q · Nutzbarkeit | N · Eigenständigkeit |
|---|---|---|
| 0 | Kern verfehlt | Übliche Lösung oder kein Ansatz |
| 1 | Pflicht verletzt oder erhebliche Reparatur nötig | Variation ohne neuen Mechanismus |
| 2 | Nach höchstens geringer sprachlicher Korrektur verwendbar | Substanziell anderer Ansatz oder neuartige Verbindung |
| 3 | Unmittelbar einsetzbar, aufgabenspezifisch besonders gelungen | Unerwarteter Mechanismus, der die Lösung im Kern verändert |

Die Skalen sind ordinal. Weder Mittelwert noch gewichtete Summe entscheiden. Für Q ab 2
müssen die drei fallbezogenen Mindestprüfungen, die Wortgrenze und gegebenenfalls der
wörtliche Satz erfüllt sein. Wörter sind durch Leerraum getrennte Einheiten.
Die Abweichung von 26 vorab beschriebenen Beispielen ist kein Beweis weltweiter Neuheit.
Der N-Prüfer berücksichtigt auch offensichtliche Standardwege außerhalb der Liste.
Ein falsch addierter Zahlenfall kann didaktisch einfallsreich sein und fällt bei Q durch.

## Prüfprotokoll

1. Zwei getrennte Codex-Durchgänge mit GPT-6.3 Astra xhigh, frischem Kontext je Paket,
   ohne zugelassene Werkzeugnutzung und ohne Erinnerungen. Der [Prüfcode](../../../local_llm_benchmark/creativity_judge.py)
   enthält die vollständigen Instruktionen. Je Paket höchstens eine Antwort je Aufgabe.
   Zufällige Zuordnung pro Achse, keine Modellnamen, Zeiten, Seeds oder früheren
   Bewertungen. Der Q-Prüfer sieht Mindestanforderungen und objektive Checks,
   der N-Prüfer die Idee hinter dem Auftrag und die typischen Lösungen. Beide belegen
   ihr Urteil durch ein überprüftes Originalzitat. Die Prüfer nutzen dasselbe Modell,
   daher können sich systematische Fehler wiederholen.
2. Vor dem Modellstart sechs konstruierte Kontrolltexte. Zehn vorab spezifizierte
   Schwellenentscheidungen stimmten. Eine ergänzende positive Probe nach diesen sechs
   lag auf beiden Achsen bei 3. Keine Aussage über die Güte bei neuen Modellantworten.
3. Beide Einzelurteile werden vor dem Gruppieren festgeschrieben. Pro Aufgabe ordnet
   ein weiterer blinder Durchgang die neutralen Beschreibungen des N-Prüfers nach
   Wirkprinzip. Die Anzahl verschiedener Familien, auch separat unter brauchbaren
   Antworten, zeigt Bandbreite. Exklusivität bezieht sich nur auf diese Stichprobe.
   Gruppen sind explorativ und verändern die Einzelurteile nicht.
4. Eine optionale Leseprobe pro Aufgabe wird unabhängig von den Noten ausgewählt.
   Die persönliche Einschätzung bleibt vom Codex-Urteil getrennt. Sechs Einzelaufgaben
   sind keine belastbare Rangliste allgemeiner Kreativität oder ganzer Fachgebiete.

## Betrieb

Im Projektstamm mit Python ab 3.11. Die Offline-Tests brauchen weder Ollama noch Codex.

```sh
python3 -B -m unittest discover -s tests -p test_creativity.py
python3 -B -m local_llm_benchmark.creativity_suite status
python3 -B -m local_llm_benchmark.creativity_suite pause
```

Der erste Schritt `python3 -B -m local_llm_benchmark.creativity_judge`
für eine neue Messung benötigt die Codex-CLI und verbraucht Kontingent. Danach erzeugt
`python3 -B -m local_llm_benchmark.creativity_suite prepare` einmalig den Plan
mit den Prüfsummen. Nur nach verifizierter Freigabe mit demselben Modul und
`start PLAN_SHA256 --review` beginnen. `resume PLAN_SHA256 --review` hebt eine
gewünschte Pause ausdrücklich auf. Bereits gestartete Versuche werden nie neu gezogen.
Die Pause wartet die laufende Antwort oder das aktuelle Prüfpaket ab. Bei fremder
Last oder erhöhtem Speicherdruck wartet die Zulassung. Ein Stopp während der
Antwort bleibt als technischer Ausfall erhalten. Bei ungeklärtem Prozessabbruch,
Quelländerung oder ungültigem Prüfergebnis ist eine Untersuchung erforderlich.
Das Modell läuft lokal. Bei vollständigem Lauf gehen für die Bewertung bis zu 78
anonyme Antwortpakete und sechs Ideenpakete über die Codex-CLI an den Prüfdienst.
Rohdaten, Zuordnungen, Prüfprotokolle und Berichte bleiben zunächst im ignorierten
Verzeichnis `results/agentic-studies/creativity-v0.1/`.
