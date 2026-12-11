# Zwei Mistral-Profile: technische Qualifikation v0.1

Der Eigentümer möchte beide heruntergeladenen Q8-Modelle testen und hat die
Startprofile ausdrücklich bestätigt: Mistral Small 3.2 mit Temperatur 0,15,
Ministral 3 14B Reasoning mit Temperatur 1,0, jeweils 131.072 Kontexttokens,
kein Token-Gesamtlimit und 60 Minuten je vollständigem Versuch.

Diese Phase qualifiziert die Anbindung. Sie erzeugt keine Antworten auf die
25 Benchmarkfälle und keine Modellqualitätswertung. Der spätere vollständige
Vergleich umfasst je Modell dieselben 86 Positionen, insgesamt 172, mit den
Seeds 42 und 314159. Der eigentliche Lauf erhält einen eigenen eingefrorenen
Plan nach erfolgreicher technischer Prüfung.

Die genaue Modellidentität, Q8-Quantisierung, Vorlagen und Parameter werden
gebunden. Die übrigen expliziten Samplerwerte entsprechen den bereits
festgehaltenen Standardwerten des gepinnten Ollama 0.40.17: top_p 0,9,
top_k 40, min_p 0, repeat_penalty 1 und presence_penalty 0. Sie sind keine
Behauptung über optimale oder zusätzlich vom Hersteller empfohlene Werte.

## Reasoning und Ausgabeformat

Beide installierten Artefakte melden keinen nativen Thinking-Schalter. Es wird
kein erfundener `think`-Wert gesendet. Small bleibt ein Instruct-Modell.
Ministral erhält vor den unveränderten Harness-Systemanweisungen die genaue
Reasoning-Anweisung aus seinem offiziellen heruntergeladenen GGUF-Template.

Ministrals tatsächlich ausgegebene äußere `[THINK]`-Markierung wird von der
Endantwort getrennt. Nur echte Modellzeichen werden dem Thinking-Kanal
zugeordnet; fehlendes Denken wird nicht rekonstruiert. Originale native Events
werden während der Generierung unverändert gespeichert. Für die exakte
Zuordnung wird jeweils eine vollständige native Antwort gepuffert, bevor die
Client-Events weitergereicht werden. Tokenwerte, Abschlüsse und Werkzeugobjekte
bleiben erhalten. Dies ist eine ausdrücklich neue Anbindungsbedingung.

Vorhandenes Thinking wird beim nächsten Aufruf mit den richtigen Mistral-Tokens
im Antwortinhalt wiedergegeben, weil dieses Template ein natives `thinking`-
Feld nicht selbst rendert. Keine fremden oder fehlenden Inhalte werden ergänzt.

Small verwendet das native JSON-Schema für Mini. Bei Ministral würde eine
reine JSON-Grammatik die äußere Reasoning-Markierung verhindern. Dort wird die
Grammatik deshalb ausdrücklich nicht an Ollama weitergegeben; Minis sichtbare
Anweisungen, Schema und nachgelagerter Aktionsvalidator bleiben unverändert.
Die Qualifikation beansprucht keinen nativen strikten JSON-Modus für Ministral.
Die Anfrage-, Ausgabe- und Verlaufsänderungen werden in den Wire-Belegen
gespeichert und dürfen später nicht als identischer historischer Mini-Modus
ausgegeben werden.

## Prüfablauf und Betrieb

Jedes Modell hat einen eigenen unveränderlichen Plan: eine Ein-Token-Probe für
exakte Tokenparität, ein Mini-Lese-/Abschlusszyklus mit zwei Anfragen und je eine
echte Pi-, Mirror- und Vibe-Leseprobe mit höchstens vier Anfragen. Insgesamt
höchstens 15 Anfragen pro Modell, 30 für beide. Der erste fehlgeschlagene
Prüfpunkt stoppt das betreffende Modell; keine automatische Wiederholung oder
Parameteranpassung. Die absichtlich begrenzte Tokenparitätsprobe darf mit
`length` enden und erhält keine Qualitätswertung.

Der frische Prüfwert steht ausschließlich in einer schreibgeschützten Datei.
Die CLIs müssen ihn über echte Werkzeuge lesen und korrekt zurückgeben. Die
OS-Sandbox wird vor einer Generierung geprüft. Bei Ministral muss Mini außerdem
tatsächlich ausgegebenes Thinking beim Folgeaufruf erhalten. Pi kennzeichnet
das Reasoning-Modell entsprechend; seine UI-Stufe ist kein behaupteter nativer
Ollama-Schalter. Fehlende CLI-Verlaufswiedergabe bleibt ausdrücklich sichtbar.

Der genaue GGUF-Runner zählt inklusive seiner BOS-Semantik; Zeichen-/Token-
Schätzungen werden nicht zugelassen. 131.072 ist die Anfrageneinstellung,
kein Nachweis über Qualität auf vollständig gefüllten Fenstern. Normale
Speicherlast und ein exklusiver Backend-Zeitraum sind erforderlich. Fremde
Verbraucher werden nicht gestoppt. Eigener Prozessbaum und exakt gebundenes
eigenes Modell werden nach jeder Probe aufgeräumt. Sleep-inclusive Deadline,
Caffeinate, Ressourcenmonitor und ein dokumentierter Stoppgrund bleiben aktiv.
`pause-after-trial.json` pausiert zwischen den technischen Proben; SIGTERM/SIGINT
lösen einen kontrollierten Abbruch mit Prozess-/Modellbereinigung aus. Auch
dieser Abbruch erhält einen eigenen Stoppgrund und keine automatische Wiederholung.

Die historischen Fälle, Verifier, Profile, Auswertungen und Rohantworten bleiben
unverändert. Neue technische Belege liegen unter dem ignorierten Verzeichnis
`results/agentic-studies/mistral-comparison-v0.1/`. Öffentliche Veröffentlichung
ist ein gesonderter bereinigter Export, kein Push der Forschungshistorie.
