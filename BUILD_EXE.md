# .exe-Datei erstellen - Anleitung

## 🚀 **Schritt-für-Schritt Anleitung**

### 1. PyInstaller installieren
```bash
pip install pyinstaller
```

### 2. .exe-Datei erstellen
```bash
python -m PyInstaller --onefile --console --name "Kleinanzeigen-Scraper" kleinanzeigen_scraper.py
```

### 3. Zusätzliche Dateien kopieren
```bash
# JSON-Datei für Orts-Suche kopieren
copy kleinanzeigen_locations.json dist\
```

### 4. Ergebnis überprüfen
Das `dist`-Verzeichnis sollte enthalten:
- `Kleinanzeigen-Scraper.exe` - Hauptprogramm
- `kleinanzeigen_locations.json` - Orts-Datenbank

## 📁 **Verzeichnisstruktur nach dem Build**

```
kleinanzeigenWohnungsGrabber/
├── dist/                           # PyInstaller Output
│   ├── Kleinanzeigen-Scraper.exe   # Hauptprogramm
│   └── kleinanzeigen_locations.json # Orts-Datenbank
├── build/                          # PyInstaller Build-Dateien (kann gelöscht werden)
├── *.spec                          # PyInstaller Spec-Datei (kann gelöscht werden)
└── ... (andere Projektdateien)
```

## 🎯 **Verwendung der .exe**

### **Einfache Verwendung:**
1. Öffnen Sie das `dist`-Verzeichnis
2. Doppelklicken Sie auf `Kleinanzeigen-Scraper.exe`
3. Ein Konsolenfenster öffnet sich
4. Folgen Sie den Anweisungen

### **Erste Ausführung:**
- Automatische Erstellung der `config.ini`
- Telegram-Setup-Anleitung wird angezeigt
- Konfiguration kann angepasst werden

## 🔧 **PyInstaller-Optionen erklärt**

- `--onefile`: Erstellt eine einzelne .exe-Datei
- `--console`: Zeigt ein Konsolenfenster an
- `--name`: Name der .exe-Datei
- `kleinanzeigen_scraper.py`: Hauptscript

## 📦 **Weitergabe der .exe**

### **Minimales Paket:**
```
dist/
├── Kleinanzeigen-Scraper.exe
└── kleinanzeigen_locations.json
```

### **Vollständiges Paket:**
```
Kleinanzeigen-Scraper/
├── Kleinanzeigen-Scraper.exe
├── kleinanzeigen_locations.json
├── README.md
└── TELEGRAM_SETUP.md
```

## ⚠️ **Wichtige Hinweise**

- **JSON-Datei nicht vergessen**: `kleinanzeigen_locations.json` muss im gleichen Verzeichnis sein
- **Erste Ausführung**: Erstellt automatisch `config.ini`
- **Konfiguration**: Bearbeiten Sie `config.ini` nach Ihren Wünschen
- **Telegram**: Bot-Token und Chat-ID in `config.ini` eintragen

## 🚀 **Vorteile der .exe**

- ✅ **Keine Python-Installation** nötig
- ✅ **Einfache Bedienung** per Doppelklick
- ✅ **Portable** - funktioniert auf jedem Windows-PC
- ✅ **Konsolenfenster** für alle Informationen
- ✅ **Automatische Konfiguration**

## 🔄 **Build-Prozess wiederholen**

Bei Änderungen am Code:
1. Code ändern
2. PyInstaller-Befehl erneut ausführen
3. JSON-Datei erneut kopieren
4. Neue .exe testen

Die .exe-Dateien werden automatisch von Git ignoriert! 🎯
