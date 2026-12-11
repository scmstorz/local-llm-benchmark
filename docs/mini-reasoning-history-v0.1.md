# Mini: native Reasoning-Historie v0.1

Die bisherige Mini-Historie übernahm nach einer Werkzeugaktion nur die sichtbare JSON-Antwort. Separates Ollama-`thinking` blieb im Rohstream, wurde aber nicht erneut gesendet. Im Flint-Test vom 8. Dezember 2026 fehlten dadurch 27 Zeichen beim zweiten Aufruf. Der kleine funktionale Test bestand trotzdem; ein Qualitätsverlust wurde nicht nachgewiesen.

Die neue, ausdrücklich aktivierte Bedingung heißt `mini-native-thinking-history-v0.1`. Die bisherigen Mini-Kernel und ihre Standardsemantik bleiben unverändert. Neue Läufe können sie so verwenden:

```python
from local_llm_benchmark.mini_reasoning_history import configured

with configured():
    # Den gesamten Start-/Call-/Step-Ablauf des gewählten Mini-Adapters ausführen.
    ...
```

Die Komposition erfasst Mini-Coding v0.3, Mini-Log v0.5 und die Dokumenten-Kernel einschließlich ihres v0.2-Wrappers. Sie muss im Controller ausdrücklich aktiviert und im neuen Vergleichsplan gebunden sein. Die alten CLI-Einstiegspunkte aktivieren sie nicht automatisch. Ein bereits begonnener Lauf ohne passende Historienmarkierung wird innerhalb dieser Komposition vor dem nächsten Modellaufruf oder der nächsten Aktion abgewiesen. Bestehende Studien werden nicht nachträglich umgestellt.

Beim Start erhält `run.json` eine Historienmarkierung mit Policy-ID und Implementierungs-Prüfsumme. Nach jedem nicht abschließenden Modellzug werden Rohstream und Antwort anhand ihrer vorhandenen Prüfsummen kontrolliert. Die Historie erhält nur das tatsächlich zurückgegebene Thinking, mit unverändertem Unicode, Leerzeichen und Zeilenumbrüchen, als eigenes `thinking`-Feld der zugehörigen Assistant-Nachricht. Aktionsparser und Werkzeugausführung lesen weiterhin ausschließlich die sichtbare JSON-Antwort.

Der bisher normalisierte Aktionsinhalt und die Werkzeugbeobachtung bleiben erhalten. Nachrichten- und Request-Artefakte erhalten passende neue Prüfsummen; die Thinking-Herkunft wird im Zug protokolliert. Der Gateway rekonstruiert keine fehlenden Gedanken. Ohne zurückgegebenes Thinking wird kein Feld erfunden. Unvollständige, manipulierte oder nicht zu Antwort und Historie passende Streams werden abgewiesen.

Die Regel schreibt native Ollama-Historie. Ob ein bestimmter Modell-Renderer dieses Feld tatsächlich berücksichtigt, muss zusätzlich im jeweiligen Modellprofil geprüft werden. Der Flint-Renderer unterstützt es. Die Regel ändert weder Sampling noch Reasoning-Steuerung, Werkzeuge, Prompt, Aufgabenbewertung oder Zeit-/Kontextgrenzen.

Die neue technische Qualifikation `flint_mini_history_qualification` verwendet dieselbe Mini-Aktionsschematik und denselben Prompt wie die vorherige Flint-Leseprobe, aber die neue Historienfunktion. Sie lässt genau einen Lese-/Finish-Versuch mit höchstens zwei Generierungen zu. Nicht leeres Thinking aus der ersten Antwort muss unverändert im zweiten Client-Request erscheinen; anschließend wird dies zusätzlich am tatsächlich an Ollama gesendeten Request geprüft. Es gelten weiterhin 131.072 Kontext, Hersteller-Sampling, 60 Minuten, normaler Speicherdruck und Bereinigung. Kein automatischer Retry und kein vollständiger Leistungsvergleich.

Die Offline-Prüfung umfasst exakte Unicode-/Whitespace-Erhaltung, aktionsähnlichen Text im Thinking, fehlendes Thinking, fehlerhafte Streams, Manipulationsschutz, unveränderte Standardsemantik, Ablehnung alter Läufe ohne Änderung ihrer Dateien sowie mehrere echte Aufrufketten mit einem simulierten Modellclient. Die qualifizierende Live-Probe prüft nur einen kurzen Verlauf; sie belegt keine allgemeine Qualitätsverbesserung.
