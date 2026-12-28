# Coding-Vergleich v0.4 · Was die Werkzeuge lesen dürfen

## Anlass

Am 26. Dezember 2026 forderte Flint über Mirror in Versuch c004 des
[Laufs v0.3](repository-tools-v0.3.md) eine Suche nach Datenbanken ab `/` an.
Die Shell lieferte 20 Dateipfade unter `/Library` und `/usr`. In dieser
Antwort standen keine Datenbankinhalte. Später erreichten weitere Suchen
auch `/opt`. Ein pausierter Start der Folgeaufgabe hätte den laufenden
Prozess weiterarbeiten lassen. Deshalb wurde dieser Versuch manuell beendet.
Die protokollierte Unterbrechung der Verbindung ist eine Folge dieses Eingriffs.
Die drei zuvor abgenommenen Lösungen und der Abbruch bleiben separat archiviert.

Zwei Entscheidungen hatten das ermöglicht. In v0.3 konnten Mirror und Vibe
viele Befehle unmittelbar an eine Shell übergeben. Die damalige macOS-Regel
ließ Lesezugriffe generell zu und sperrte einzelne Verzeichnisbäume.

## Änderungen

1. **Werkzeuge.** Der [Adapter](../../local_llm_benchmark/repository_tools.py)
   führt die Such- und Lesebefehle über die freigegebene Dateiliste der
   Aufgabe. Unbekannte Befehle, Umleitungen und Zugriffe außerhalb der Aufgabe
   liefern einen Fehler. Es gibt keinen Rückfall auf die native Shell.
   Mirror und Vibe behalten den öffentlichen Testbefehl und können ein
   einzelnes Python-Skript im vorgesehenen Testordner ausführen.
   Der Adapter prüft auch die Pfade der nativen Dateiwerkzeuge.
2. **Betriebssystem.** Die [macOS-Regeln](../../local_llm_benchmark/repository_sandbox.py)
   der beteiligten Coding-Prozesse erlauben gezielt die jeweilige Arbeitskopie,
   die benötigten Programme, Laufzeitdateien und den lokalen Zustand des
   Harnesses. Die Tests für den erzeugten Code einschließlich der Abnahme
   erhalten eine eigene Regel. Schreibrechte und Netzwerkziele bleiben begrenzt.
3. **Prüfung.** Die [Regressionstests](../../tests/test_repository_tools.py)
   prüfen die tatsächlich beobachteten Befehlsformen, einschließlich verketteter
   Befehle. Die [installierten Programme](../../tests/test_coding_harness_study.py)
   müssen nach abgewiesenen Aktionen weiterhin regulär lesen und Tests starten
   können. Die Prüfung umfasst auch Mini, Pi und die separaten
   [OpenCode-Proben](opencode-offline-v0.4.json).

## Grenzen und Vergleichbarkeit

Der macOS-Programmstarter benötigt Lesezugriff auf den Verzeichniseintrag
`/`. Die Freigabe gilt exakt dort. Direkt gestarteter Testcode kann die
oberste Ebene auflisten. In den OS-Proben waren Auflistungen von `/Users`,
`/Library`, `/usr`, `/opt`, `/Volumes` und `/private/tmp` gesperrt.
Die Arbeitskopie ist keine virtuelle Maschine. Programme benötigen weiterhin
einzelne Laufzeitdateien außerhalb der Aufgabe. Die Prüfungen beziehen sich
auf die lokalen Versionen und die getesteten Zugriffspfade.

Wegen der veränderten Werkzeugrechte beginnt v0.4 mit einer eigenen
Qualifikation und einem neuen Plan für alle 120 Positionen. Profile,
Aufgaben, Seeds und Zeitbudgets bleiben gleich. Die beiden früheren
Teilläufe gehen nicht in das Ergebnis ein.
