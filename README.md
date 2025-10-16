# Kleinanzeigen Wohnungsscraper

Ein intelligenter Python-Scraper für Wohnungsanzeigen auf Kleinanzeigen.de mit Telegram-Benachrichtigungen.

## 🚀 Features

- **Intelligente Zeit-Intervalle**: Tag (20-40min) / Nacht (90-180min)
- **Telegram-Benachrichtigungen**: Sofortige Benachrichtigungen über neue Wohnungen
- **Multi-Chat-Support**: Mehrere Empfänger möglich
- **Bot-Schutz**: Zufällige Intervalle verhindern Erkennung
- **Automatisches Cleanup**: Entfernt nicht mehr verfügbare Wohnungen
- **Konfigurierbar**: Alle Parameter in `config.ini` anpassbar

## 📦 Installation

1. **Repository klonen:**
```bash
git clone https://github.com/username/kleinanzeigenWohnungsGrabber.git
cd kleinanzeigenWohnungsGrabber
```

2. **Dependencies installieren:**
```bash
pip install -r requirements.txt
```

3. **Erste Ausführung:**
```bash
python kleinanzeigen_scraper.py
```

Das System erstellt automatisch eine `config.ini` mit Standard-Einstellungen.

## ⚙️ Konfiguration

### Automatische Config-Generierung

Bei der ersten Ausführung wird automatisch eine `config.ini` erstellt mit:
- **Ort**: Berlin
- **Radius**: 10km  
- **Max. Preis**: 1500€
- **Zimmer**: 3
- **Telegram**: Deaktiviert

### Manuelle Anpassung

Bearbeiten Sie `config.ini` nach Ihren Wünschen:

```ini
[SEARCH]
ort = berlin
radius = 10
max_preis = 1500
zimmer = 3

[TELEGRAM]
enabled = true
bot_token = BOT_TOKEN
chat_ids = CHAT_ID(s)
```

## 📱 Telegram-Setup

1. **Bot erstellen** mit `@BotFather`
2. **Chat-ID finden** (siehe `TELEGRAM_SETUP.md`)
3. **Config anpassen** in `config.ini`
4. **`enabled = true`** setzen

Detaillierte Anleitung: `TELEGRAM_SETUP.md`

## 🔧 Verwendung

### Einmaliger Scraping-Durchlauf
```bash
python kleinanzeigen_scraper.py
# Wählen Sie Option 1
```

### Kontinuierliches Scraping
```bash
python kleinanzeigen_scraper.py
# Wählen Sie Option 2
```

## 📊 Ausgabe

- **CSV-Datei**: `wohnungen.csv` mit allen gefundenen Wohnungen
- **Log-Datei**: `scraper.log` mit detaillierten Logs
- **Telegram**: Sofortige Benachrichtigungen bei neuen/entfernten Wohnungen

## 🛡️ Sicherheit

- **Gitignore**: `config.ini` wird nicht ins Repository gepusht
- **Template**: `config.ini.template` als Vorlage
- **Sichere Defaults**: Telegram standardmäßig deaktiviert

## 📁 Dateien

```
├── kleinanzeigen_scraper.py    # Hauptscript
├── config.ini.template         # Config-Vorlage
├── requirements.txt            # Python-Dependencies
├── TELEGRAM_SETUP.md          # Telegram-Anleitung
├── .gitignore                 # Git-Ausschlüsse
└── README.md                  # Diese Datei
```

## 🚨 Wichtige Hinweise

- **Respektvolle Nutzung**: Verwenden Sie angemessene Intervalle
- **Bot-Schutz**: Das System verwendet zufällige Intervalle
- **Datenschutz**: Keine sensiblen Daten im Repository
- **Updates**: Regelmäßige Updates empfohlen

## 📝 Lizenz

Dieses Projekt steht unter der MIT-Lizenz.

## 🤝 Contributing

Beiträge sind willkommen! Bitte erstellen Sie einen Pull Request.

## 🔧 .exe-Datei erstellen

### PyInstaller installieren
```bash
pip install pyinstaller
```

### .exe erstellen
```bash
python -m PyInstaller --onefile --console --name "Kleinanzeigen-Scraper" kleinanzeigen_scraper.py
```

### Zusätzliche Dateien kopieren
```bash
# JSON-Datei für Orts-Suche kopieren
copy kleinanzeigen_locations.json dist\
```

### Ergebnis
- **Hauptdatei**: `dist/Kleinanzeigen-Scraper.exe`
- **Zusätzlich**: `dist/kleinanzeigen_locations.json`
- **Verwendung**: Doppelklick auf die .exe-Datei

### Vorteile der .exe
- ✅ Keine Python-Installation nötig
- ✅ Einfache Bedienung per Doppelklick
- ✅ Portable - funktioniert auf jedem Windows-PC
- ✅ Konsolenfenster für alle Informationen

## 📞 Support

Bei Fragen oder Problemen erstellen Sie ein Issue im Repository.