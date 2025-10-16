# Telegram Bot Setup für Kleinanzeigen Scraper

## 🤖 Telegram Bot erstellen

### 1. Bot erstellen
1. Öffne Telegram und suche nach `@BotFather`
2. Starte eine Unterhaltung mit `/start`
3. Erstelle einen neuen Bot mit `/newbot`
4. Gib einen Namen für deinen Bot ein (z.B. "Wohnungs Scraper")
5. Gib einen Benutzernamen ein (z.B. "wohnungs_scraper_bot")
6. **WICHTIG**: Speichere den Bot Token, den du erhältst!

### 2. Chat ID finden
1. Starte eine Unterhaltung mit deinem neuen Bot
2. Sende eine beliebige Nachricht an den Bot
3. Öffne diesen Link in deinem Browser:
   ```
   https://api.telegram.org/bot<DEIN_BOT_TOKEN>/getUpdates
   ```
4. Suche nach `"chat":{"id":` - die Zahl danach ist deine Chat ID

### 3. Konfiguration
Bearbeite die `config.ini` Datei:

```ini
[TELEGRAM]
enabled = true
bot_token = DEIN_BOT_TOKEN_HIER
chat_id = DEINE_CHAT_ID_HIER
```

## 📱 Beispiel-Nachrichten

### Neue Wohnung:
```
🏠 🆕 NEU

Titel: Schöne 4-Zimmer-Wohnung
Preis: 1.000 €
Größe: 100 m²
Zimmer: 4 Zi.
Ort: Berlin
Link: Zur Anzeige
```

### Entfernte Wohnung:
```
🚫 ❌ ENTFERNT

Titel: Alte Wohnung
Preis: 800 €
Größe: 80 m²
Zimmer: 3 Zi.
Ort: Berlin
```

## 🔧 Features

- ✅ **Sofortige Benachrichtigungen** bei neuen Wohnungen
- ✅ **Warnung** wenn Wohnungen entfernt werden
- ✅ **Formatierte Nachrichten** mit allen wichtigen Details
- ✅ **Direkte Links** zu den Anzeigen
- ✅ **Emojis** für bessere Übersichtlichkeit

## 🛠️ Troubleshooting

### Bot antwortet nicht:
- Prüfe, ob der Bot Token korrekt ist
- Stelle sicher, dass du eine Nachricht an den Bot gesendet hast
- Prüfe, ob die Chat ID korrekt ist

### Nachrichten kommen nicht an:
- Prüfe, ob `enabled = true` in der config.ini steht
- Schaue in die Log-Datei für Fehlermeldungen
- Teste den Bot manuell mit einer einfachen Nachricht
