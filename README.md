# anti-idle

## Python-Applikation zur Simulation von Tastatureingaben unter Windows

### Vorbereitung

pip install pynput pyinstaller

### Der Python-Code (src/anti-idle.py)

Das Program enthält bereits ein kleines Standard-Wörterbuch, das man aber direkt im Textfeld der App beliebig erweitern oder ersetzen kann.

Um Umlaute (ä, ö, ü, ß) zuverlässig unter Windows zu tippen, wird die Bibliothek pynput benötigt.

Die Windows-Tastenanschläge werden an das aktuell aktive Fenster gesendet (auch nach einem Fensterwechsel) und anschließend in der dummy_log.txt festgehalten.
Über den Button "IN DEN HINTERGRUND" kann das Fenster minimiert werden, während die App weiterläuft.

Die dummy_log.txt Datei wird nach ca. 10 KByte grösse überschrieben und bei schliessen der App ebenfalls gelöscht.

### Eigenständige .exe-Datei erstellen.

Mit dem Modul PyInstaller generieren ich eine exe-Datei, die auf jedem Windows-System ohne Python-Installation läuft.

Dazu folgende Schritte durchführen:

1. Eingabeaufforderung Öffnen (cmd) oder Powershell

2. In die Projektwurzel navigieren.

3. Folgenden Befehl ausführen:

pyinstaller --noconsole --onefile --name "<eigner Programname>" src/anti-idle.py

- --noconsole: Verhindert, dass beim Starten der .exe im Hintergrund ein Konsolenfenster aufgeht.

- --onefile: Packt Python und alle Bibliotheken in eine einzige .exe Datei

- --name: Legt den Namen der fertigen Datei fest.

4. Die neu erstellte .exe-Datei wird im Unterverzeichnis dist erstellt. 

5. Den unterordner build kann man bedenkenloss löschen.


