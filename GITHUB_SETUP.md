# GitHub Repository Setup

## 🚀 **Repository erstellen:**

### 1. GitHub Repository erstellen
1. Gehen Sie zu [GitHub.com](https://github.com)
2. Klicken Sie auf "New repository"
3. Repository-Name: `Kleinanzeigen_Wohnungsscraper`
4. Beschreibung: `Intelligenter Wohnungsscraper für Kleinanzeigen.de mit Ort-ID-Suche und Telegram-Integration`
5. Wählen Sie "Public" oder "Private"
6. **NICHT** "Add a README file" auswählen (wir haben bereits eine)
7. Klicken Sie auf "Create repository"

### 2. Lokales Repository mit GitHub verbinden
```bash
git remote add origin https://github.com/IHR_USERNAME/Kleinanzeigen_Wohnungsscraper.git
```

### 3. Code zu GitHub pushen
```bash
git branch -M main
git push -u origin main
```

## 📋 **Repository-Inhalt:**

### **Hauptdateien:**
- `kleinanzeigen_scraper.py` - Hauptprogramm
- `kleinanzeigen_locations.json` - Orts-Datenbank
- `requirements.txt` - Python-Abhängigkeiten
- `README.md` - Dokumentation
- `BUILD_EXE.md` - .exe-Erstellung
- `TELEGRAM_SETUP.md` - Telegram-Setup

### **Konfiguration:**
- `.gitignore` - Git-Ignore-Datei
- `config.ini` - **Wird NICHT committet** (sensibel)

### **Tools:**
- `tools/kleinanzeigen_location_lookup.py` - Orts-Suche-Tool

## 🎯 **Repository-Features:**

- ✅ **Vollständige Dokumentation**
- ✅ **Automatische .exe-Erstellung**
- ✅ **Telegram-Integration**
- ✅ **Ort-ID-Suche**
- ✅ **GitHub-sichere Konfiguration**
- ✅ **Umfassende README**

## 📱 **Nach dem Push:**

1. **Repository ist öffentlich verfügbar**
2. **README.md wird als Hauptseite angezeigt**
3. **Andere können das Projekt klonen**
4. **Issues und Pull Requests möglich**

## 🔧 **Lokale Entwicklung fortsetzen:**

```bash
# Änderungen hinzufügen
git add .
git commit -m "Beschreibung der Änderungen"
git push
```

Das Repository ist jetzt bereit für die Weitergabe! 🚀
