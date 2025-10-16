#!/usr/bin/env python3
"""
Kleinanzeigen Wohnungsscraper
Überwacht alle 30 Minuten nach neuen Wohnungen auf Kleinanzeigen
"""

import requests
from bs4 import BeautifulSoup
import configparser
import csv
import time
import os
from datetime import datetime
import hashlib
import logging
import random
import json
import re

class KleinanzeigenScraper:
    def __init__(self, config_file='config.ini'):
        self.config_file = config_file
        self.config = configparser.ConfigParser()
        
        # Prüfe ob config.ini existiert, wenn nicht erstelle sie
        if not os.path.exists(config_file):
            self.create_default_config()
            self.show_telegram_setup_info()
        
        self.config.read(config_file)
        
        # Konfiguration laden
        self.ort = self.config.get('SEARCH', 'ort')
        self.radius = self.config.get('SEARCH', 'radius')
        self.max_preis = self.config.get('SEARCH', 'max_preis')
        self.zimmer = self.config.get('SEARCH', 'zimmer')
        # check_interval wird nicht mehr verwendet - intelligente Zeit-Intervalle werden verwendet
        self.output_file = self.config.get('SETTINGS', 'output_file')
        
        # Telegram-Konfiguration
        self.telegram_enabled = self.config.getboolean('TELEGRAM', 'enabled', fallback=False)
        self.telegram_bot_token = self.config.get('TELEGRAM', 'bot_token', fallback='')
        
        # Chat-IDs als Liste verarbeiten
        chat_ids_str = self.config.get('TELEGRAM', 'chat_ids', fallback='')
        if chat_ids_str:
            self.telegram_chat_ids = [chat_id.strip() for chat_id in chat_ids_str.split(',') if chat_id.strip()]
        else:
            self.telegram_chat_ids = []
        
        # Zeit-Intervall-Konfiguration
        self.day_min_minutes = self.config.getint('TIME_INTERVALS', 'day_min_minutes', fallback=20)
        self.day_max_minutes = self.config.getint('TIME_INTERVALS', 'day_max_minutes', fallback=40)
        self.night_min_minutes = self.config.getint('TIME_INTERVALS', 'night_min_minutes', fallback=60)
        self.night_max_minutes = self.config.getint('TIME_INTERVALS', 'night_max_minutes', fallback=120)
        
        # Logging einrichten (früh für Fehlerbehandlung)
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('scraper.log'),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)
        
        # Ort-ID ermitteln
        self.location_id = self.get_location_id(self.ort)
        
        # URL zusammenbauen
        self.base_url = "https://www.kleinanzeigen.de/s-wohnung-mieten/"
        self.url = f"{self.base_url}{self.ort}/anzeige:angebote/preis::{self.max_preis}/c203l{self.location_id}r{self.radius}+wohnung_mieten.zimmer_d:{self.zimmer}%2C"
        
        # CSV-Datei initialisieren
        self.init_csv()
        
        # Set für bereits gefundene Wohnungen (verhindert Duplikate)
        self.seen_apartments = set()
        self.load_existing_apartments()
    
    def init_csv(self):
        """CSV-Datei initialisieren falls sie nicht existiert"""
        if not os.path.exists(self.output_file):
            with open(self.output_file, 'w', newline='', encoding='utf-8') as csvfile:
                writer = csv.writer(csvfile)
                writer.writerow(['Datum', 'Titel', 'Preis', 'Größe', 'Zimmer', 'Ort', 'URL', 'Hash'])
    
    def load_existing_apartments(self):
        """Bereits bekannte Wohnungen aus CSV laden"""
        if os.path.exists(self.output_file):
            with open(self.output_file, 'r', encoding='utf-8') as csvfile:
                reader = csv.DictReader(csvfile)
                for row in reader:
                    self.seen_apartments.add(row['Hash'])
    
    def get_apartment_hash(self, title, price, size, rooms, location):
        """Eindeutigen Hash für Wohnung erstellen"""
        content = f"{title}{price}{size}{rooms}{location}"
        return hashlib.md5(content.encode()).hexdigest()
    
    def send_telegram_message(self, message):
        """Sende Nachricht über Telegram Bot an alle konfigurierten Chat-IDs"""
        if not self.telegram_enabled or not self.telegram_bot_token or not self.telegram_chat_ids:
            return False
        
        success_count = 0
        total_count = len(self.telegram_chat_ids)
        
        for chat_id in self.telegram_chat_ids:
            try:
                url = f"https://api.telegram.org/bot{self.telegram_bot_token}/sendMessage"
                data = {
                    'chat_id': chat_id,
                    'text': message,
                    'parse_mode': 'HTML'
                }
                response = requests.post(url, data=data, timeout=10)
                response.raise_for_status()
                success_count += 1
                self.logger.info(f"Telegram-Nachricht erfolgreich an Chat-ID {chat_id} gesendet")
            except Exception as e:
                self.logger.error(f"Fehler beim Senden der Telegram-Nachricht an Chat-ID {chat_id}: {e}")
        
        self.logger.info(f"Telegram-Nachrichten: {success_count}/{total_count} erfolgreich gesendet")
        return success_count > 0
    
    def format_apartment_message(self, apartment, is_new=True):
        """Formatiere Wohnungsdaten für Telegram"""
        status = "🆕 NEU" if is_new else "❌ ENTFERNT"
        emoji = "🏠" if is_new else "🚫"
        
        message = f"{emoji} <b>{status}</b>\n\n"
        message += f"<b>Titel:</b> {apartment.get('title', apartment.get('Titel', 'Unbekannt'))}\n"
        message += f"<b>Preis:</b> {apartment.get('price', apartment.get('Preis', 'Unbekannt'))}\n"
        message += f"<b>Größe:</b> {apartment.get('size', apartment.get('Größe', 'Unbekannt'))}\n"
        message += f"<b>Zimmer:</b> {apartment.get('rooms', apartment.get('Zimmer', 'Unbekannt'))}\n"
        message += f"<b>Ort:</b> {apartment.get('location', apartment.get('Ort', 'Unbekannt'))}\n"
        
        if apartment.get('url'):
            message += f"<b>Link:</b> <a href='{apartment['url']}'>Zur Anzeige</a>\n"
        
        return message
    
    def get_location_id(self, location_input):
        """Ermittle die Kleinanzeigen-interne Orts-ID"""
        try:
            # Lade die Orts-Datenbank
            with open('kleinanzeigen_locations.json', 'r', encoding='utf-8') as f:
                locations = json.load(f)
            
            # Prüfe ob es eine PLZ ist (5-stellige Zahl)
            if re.match(r'^\d{5}$', location_input.strip()):
                return self.find_by_plz(location_input.strip(), locations)
            else:
                return self.find_by_name(location_input.strip(), locations)
                
        except FileNotFoundError:
            self.logger.error("kleinanzeigen_locations.json nicht gefunden!")
            return self.ask_for_location_id()
        except Exception as e:
            self.logger.error(f"Fehler beim Laden der Orts-Datenbank: {e}")
            return self.ask_for_location_id()
    
    def find_by_plz(self, plz, locations):
        """Suche Ort anhand PLZ"""
        matches = []
        for location_id, location_name in locations.items():
            if plz in location_name:
                matches.append((location_id, location_name))
        
        if not matches:
            print(f"\n[FEHLER] Keine Orte mit PLZ '{plz}' gefunden!")
            return self.ask_for_location_id()
        
        if len(matches) == 1:
            location_id, location_name = matches[0]
            print(f"[OK] Ort gefunden: {location_name} (ID: {location_id})")
            return location_id
        
        # Mehrere Treffer - automatisch den ersten nehmen oder Benutzer fragen
        print(f"\n[INFO] Mehrere Orte mit PLZ '{plz}' gefunden:")
        for i, (location_id, location_name) in enumerate(matches, 1):
            print(f"{i}. {location_name} (ID: {location_id})")
        
        # Versuche automatische Eingabe, falls nicht möglich nimm den ersten
        try:
            choice = int(input(f"Wählen Sie einen Ort (1-{len(matches)}): ")) - 1
            if 0 <= choice < len(matches):
                location_id, location_name = matches[choice]
                print(f"[OK] Gewählt: {location_name} (ID: {location_id})")
                return location_id
            else:
                print("[WARN] Ungültige Auswahl, nehme ersten Treffer")
                location_id, location_name = matches[0]
                print(f"[OK] Automatisch gewählt: {location_name} (ID: {location_id})")
                return location_id
        except (ValueError, EOFError):
            # Automatisch den ersten Treffer nehmen
            location_id, location_name = matches[0]
            print(f"[OK] Automatisch gewählt (erster Treffer): {location_name} (ID: {location_id})")
            return location_id
    
    def find_by_name(self, name, locations):
        """Suche Ort anhand Name"""
        name_lower = name.lower()
        matches = []
        
        for location_id, location_name in locations.items():
            if name_lower in location_name.lower():
                matches.append((location_id, location_name))
        
        if not matches:
            print(f"\n[FEHLER] Kein Ort mit Name '{name}' gefunden!")
            return self.ask_for_location_id()
        
        if len(matches) == 1:
            location_id, location_name = matches[0]
            print(f"[OK] Ort gefunden: {location_name} (ID: {location_id})")
            return location_id
        
        # Mehrere Treffer - automatisch den ersten nehmen oder Benutzer fragen
        print(f"\n[INFO] Mehrere Orte mit Name '{name}' gefunden:")
        for i, (location_id, location_name) in enumerate(matches[:10], 1):  # Max 10 anzeigen
            print(f"{i}. {location_name} (ID: {location_id})")
        
        if len(matches) > 10:
            print(f"... und {len(matches) - 10} weitere")
        
        # Versuche automatische Eingabe, falls nicht möglich nimm den ersten
        try:
            choice = int(input(f"Wählen Sie einen Ort (1-{min(10, len(matches))}): ")) - 1
            if 0 <= choice < min(10, len(matches)):
                location_id, location_name = matches[choice]
                print(f"[OK] Gewählt: {location_name} (ID: {location_id})")
                return location_id
            else:
                print("[WARN] Ungültige Auswahl, nehme ersten Treffer")
                location_id, location_name = matches[0]
                print(f"[OK] Automatisch gewählt: {location_name} (ID: {location_id})")
                return location_id
        except (ValueError, EOFError):
            # Automatisch den ersten Treffer nehmen
            location_id, location_name = matches[0]
            print(f"[OK] Automatisch gewählt (erster Treffer): {location_name} (ID: {location_id})")
            return location_id
    
    def ask_for_location_id(self):
        """Frage Benutzer nach manueller Ort-ID-Eingabe oder verwende Fallback"""
        print("\n" + "="*50)
        print("MANUELLE ORT-ID EINGABE")
        print("="*50)
        print("Beispiele für bekannte Orte:")
        print("- Berlin: 333")
        print("- Hamburg: 9409") 
        print("- München: 9108")
        print("- Nordhorn: 3014")
        print("- Paderborn: 2157")
        print("="*50)
        
        try:
            while True:
                location_id = input("Geben Sie die Kleinanzeigen Orts-ID ein: ").strip()
                if location_id.isdigit():
                    return location_id
                else:
                    print("[FEHLER] Bitte eine gültige Zahl eingeben!")
        except (EOFError, KeyboardInterrupt):
            # Fallback für automatische Umgebungen
            print("[WARN] Keine interaktive Eingabe möglich, verwende Berlin als Fallback")
            return "333"  # Berlin als Standard
    
    def create_default_config(self):
        """Erstelle eine Standard-Konfigurationsdatei"""
        config_content = """[SEARCH]
ort = berlin
radius = 10
max_preis = 1500
zimmer = 3

[SETTINGS]
output_file = wohnungen.csv

[TIME_INTERVALS]
# Tag-Modus (8-20 Uhr): Zufällige Intervalle zwischen min und max Minuten
day_min_minutes = 20
day_max_minutes = 40

# Nacht-Modus (20-8 Uhr): Zufällige Intervalle zwischen min und max Minuten  
night_min_minutes = 90
night_max_minutes = 180

[TELEGRAM]
enabled = false
bot_token = YOUR_BOT_TOKEN_HERE
# Chat-IDs (kommagetrennt für mehrere Empfänger)
chat_ids = YOUR_CHAT_ID_HERE
"""
        
        with open(self.config_file, 'w', encoding='utf-8') as f:
            f.write(config_content)
        
        print(f"[OK] Standard-Konfiguration erstellt: {self.config_file}")
    
    def show_telegram_setup_info(self):
        """Zeige Informationen zur Telegram-Einrichtung"""
        print("\n" + "="*60)
        print("TELEGRAM-BOT EINRICHTUNG")
        print("="*60)
        print("Um Benachrichtigungen über neue Wohnungen zu erhalten,")
        print("können Sie einen Telegram-Bot einrichten:")
        print()
        print("1. Erstellen Sie einen Bot mit @BotFather")
        print("2. Finden Sie Ihre Chat-ID")
        print("3. Bearbeiten Sie die config.ini Datei")
        print("4. Setzen Sie 'enabled = true'")
        print()
        print("Detaillierte Anleitung: TELEGRAM_SETUP.md")
        print("="*60)
        print()
    
    def get_next_scrape_interval(self):
        """Berechne das nächste Scraping-Intervall basierend auf der Tageszeit"""
        current_hour = datetime.now().hour
        
        if 8 <= current_hour < 20:  # Tag: 8-20 Uhr
            # Zufälliges Intervall zwischen konfigurierten Werten
            interval_minutes = random.randint(self.day_min_minutes, self.day_max_minutes)
            self.logger.info(f"Tag-Modus (8-20 Uhr): Nächstes Scraping in {interval_minutes} Minuten (Konfig: {self.day_min_minutes}-{self.day_max_minutes}min)")
        else:  # Nacht: 20-8 Uhr
            # Zufälliges Intervall zwischen konfigurierten Werten
            interval_minutes = random.randint(self.night_min_minutes, self.night_max_minutes)
            self.logger.info(f"Nacht-Modus (20-8 Uhr): Nächstes Scraping in {interval_minutes} Minuten (Konfig: {self.night_min_minutes}-{self.night_max_minutes}min)")
        
        return interval_minutes * 60  # Konvertiere zu Sekunden
    
    def scrape_apartments(self):
        """Wohnungen von Kleinanzeigen scrapen"""
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
            }
            
            response = requests.get(self.url, headers=headers, timeout=30)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Wohnungen finden (Anpassung je nach Website-Struktur)
            apartments = []
            
            # Suche nach Wohnungsanzeigen - aber nur bis zum "Alternative Anzeigen" Bereich
            apartment_elements = soup.find_all('article', class_='aditem')
            
            if not apartment_elements:
                # Alternative Selektoren versuchen
                apartment_elements = soup.find_all('div', class_='aditem')
            
            # Finde das ul-Element mit den Anzeigen außerhalb des Radius
            alt_ads_container = soup.find('ul', id='srchrslt-adtable-altads')
            
            if alt_ads_container:
                self.logger.info("Anzeigen außerhalb des Suchradius gefunden - diese werden ignoriert")
                # Entferne alle Anzeigen, die nach dem alt_ads_container kommen
                apartment_elements = [elem for elem in apartment_elements 
                                     if elem.find_parent('ul', id='srchrslt-adtable-altads') is None]
            
            for element in apartment_elements:
                try:
                    # Titel extrahieren
                    title_elem = element.find('h2') or element.find('h3') or element.find('a', class_='ellipsis')
                    title = title_elem.get_text(strip=True) if title_elem else "Kein Titel"
                    
                    # Preis extrahieren - korrekter CSS-Selektor
                    price_elem = element.find(class_='aditem-main--middle--price-shipping--price')
                    if not price_elem:
                        # Fallback-Selektoren
                        price_elem = element.find('strong', class_='price') or element.find('span', class_='price')
                    price = price_elem.get_text(strip=True) if price_elem else "Preis unbekannt"
                    
                    # Größe und Zimmer extrahieren
                    details = element.find('div', class_='aditem-main--middle')
                    size = "Unbekannt"
                    rooms = "Unbekannt"
                    
                    if details:
                        detail_text = details.get_text()
                        # Versuche Größe zu extrahieren (z.B. "100 m²")
                        import re
                        size_match = re.search(r'(\d+)\s*m²', detail_text)
                        if size_match:
                            size = size_match.group(1) + " m²"
                        
                        # Versuche Zimmeranzahl zu extrahieren
                        rooms_match = re.search(r'(\d+)\s*Zi\.', detail_text)
                        if rooms_match:
                            rooms = rooms_match.group(1) + " Zi."
                    
                    # Ort extrahieren
                    location_elem = element.find('div', class_='aditem-main--top')
                    location = "Unbekannt"
                    if location_elem:
                        location_text = location_elem.get_text()
                        # Ort aus dem Text extrahieren
                        import re
                        location_match = re.search(r'(\d{5})\s*([A-Za-zäöüÄÖÜß\s]+)', location_text)
                        if location_match:
                            location = location_match.group(2).strip()
                    
                    # URL extrahieren
                    link_elem = element.find('a')
                    url = ""
                    if link_elem and link_elem.get('href'):
                        href = link_elem.get('href')
                        if href.startswith('/'):
                            url = f"https://www.kleinanzeigen.de{href}"
                        else:
                            url = href
                    
                    # Hash erstellen
                    apartment_hash = self.get_apartment_hash(title, price, size, rooms, location)
                    
                    apartments.append({
                        'title': title,
                        'price': price,
                        'size': size,
                        'rooms': rooms,
                        'location': location,
                        'url': url,
                        'hash': apartment_hash
                    })
                    
                except Exception as e:
                    self.logger.warning(f"Fehler beim Parsen einer Wohnung: {e}")
                    continue
            
            return apartments
            
        except requests.RequestException as e:
            self.logger.error(f"Fehler beim Abrufen der Seite: {e}")
            return []
        except Exception as e:
            self.logger.error(f"Unerwarteter Fehler: {e}")
            return []
    
    def save_new_apartments(self, apartments):
        """Neue Wohnungen in CSV speichern und nicht mehr verfügbare entfernen"""
        new_count = 0
        removed_count = 0
        
        # Aktuelle Hashes der gefundenen Wohnungen
        current_hashes = {apartment['hash'] for apartment in apartments}
        
        # Lade alle bestehenden Wohnungen aus CSV
        existing_apartments = []
        if os.path.exists(self.output_file):
            with open(self.output_file, 'r', encoding='utf-8') as csvfile:
                reader = csv.DictReader(csvfile)
                for row in reader:
                    existing_apartments.append(row)
        
        # Filtere nur noch verfügbare Wohnungen
        available_apartments = [apt for apt in existing_apartments 
                              if apt['Hash'] in current_hashes]
        
        # Zähle entfernte Wohnungen
        removed_apartments = [apt for apt in existing_apartments 
                            if apt['Hash'] not in current_hashes]
        removed_count = len(removed_apartments)
        
        # Logge entfernte Wohnungen und sende Telegram-Nachrichten
        for apt in removed_apartments:
            self.logger.info(f"Wohnung nicht mehr verfügbar (entfernt): {apt['Titel']} - {apt['Preis']}")
            if self.telegram_enabled:
                message = self.format_apartment_message(apt, is_new=False)
                self.send_telegram_message(message)
        
        # Schreibe aktualisierte CSV (nur noch verfügbare + neue Wohnungen)
        with open(self.output_file, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.writer(csvfile)
            writer.writerow(['Datum', 'Titel', 'Preis', 'Größe', 'Zimmer', 'Ort', 'URL', 'Hash'])
            
            # Schreibe noch verfügbare Wohnungen
            for apt in available_apartments:
                writer.writerow([
                    apt['Datum'],
                    apt['Titel'],
                    apt['Preis'],
                    apt['Größe'],
                    apt['Zimmer'],
                    apt['Ort'],
                    apt['URL'],
                    apt['Hash']
                ])
            
            # Füge neue Wohnungen hinzu
            for apartment in apartments:
                if apartment['hash'] not in self.seen_apartments:
                    writer.writerow([
                        datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                        apartment['title'],
                        apartment['price'],
                        apartment['size'],
                        apartment['rooms'],
                        apartment['location'],
                        apartment['url'],
                        apartment['hash']
                    ])
                    self.seen_apartments.add(apartment['hash'])
                    new_count += 1
                    self.logger.info(f"Neue Wohnung gefunden: {apartment['title']} - {apartment['price']}")
                    
                    # Sende Telegram-Benachrichtigung für neue Wohnung
                    if self.telegram_enabled:
                        message = self.format_apartment_message(apartment, is_new=True)
                        self.send_telegram_message(message)
        
        return new_count, removed_count
    
    def run_once(self):
        """Einmaliger Scraping-Durchlauf"""
        self.logger.info(f"Starte Scraping für {self.ort} (Radius: {self.radius}km, Max. Preis: {self.max_preis}€)")
        self.logger.info(f"URL: {self.url}")
        
        apartments = self.scrape_apartments()
        if apartments:
            new_count, removed_count = self.save_new_apartments(apartments)
            self.logger.info(f"Scraping abgeschlossen. {len(apartments)} Wohnungen gefunden, {new_count} neue, {removed_count} entfernt.")
        else:
            self.logger.warning("Keine Wohnungen gefunden oder Fehler beim Scraping.")
    
    def run_continuous(self):
        """Kontinuierliches Scraping mit intelligenten Zeit-Intervallen"""
        self.logger.info("Starte kontinuierliches Scraping mit intelligenten Zeit-Intervallen...")
        self.logger.info("Tag-Modus (8-20 Uhr): 20-40 Minuten | Nacht-Modus (20-8 Uhr): 1-2 Stunden")
        
        try:
            while True:
                self.run_once()
                
                # Berechne nächstes Intervall basierend auf aktueller Zeit
                next_interval = self.get_next_scrape_interval()
                
                # Zeige Countdown
                hours = next_interval // 3600
                minutes = (next_interval % 3600) // 60
                if hours > 0:
                    self.logger.info(f"Warte {hours}h {minutes}min bis zum nächsten Check...")
                else:
                    self.logger.info(f"Warte {minutes}min bis zum nächsten Check...")
                
                time.sleep(next_interval)
                
        except KeyboardInterrupt:
            self.logger.info("Scraping gestoppt durch Benutzer.")
        except Exception as e:
            self.logger.error(f"Fehler im kontinuierlichen Modus: {e}")

def main():
    scraper = KleinanzeigenScraper()
    
    print("Kleinanzeigen Wohnungsscraper")
    print("=" * 40)
    print(f"Ort: {scraper.ort}")
    print(f"Radius: {scraper.radius}km")
    print(f"Max. Preis: {scraper.max_preis}€")
    print(f"Zimmer: {scraper.zimmer}")
    print(f"Check-Intervall: Intelligente Zeit-Intervalle")
    print(f"  - Tag (8-20 Uhr): {scraper.day_min_minutes}-{scraper.day_max_minutes} Minuten (zufällig)")
    print(f"  - Nacht (20-8 Uhr): {scraper.night_min_minutes}-{scraper.night_max_minutes} Minuten (zufällig)")
    print(f"Output-Datei: {scraper.output_file}")
    print("=" * 40)
    
    try:
        choice = input("Möchten Sie:\n1. Einmalig scrapen\n2. Kontinuierlich mit intelligenten Zeit-Intervallen scrapen\nWahl (1/2): ")
        
        if choice == "1":
            scraper.run_once()
        elif choice == "2":
            scraper.run_continuous()
        else:
            print("Ungültige Auswahl. Starte einmaligen Scraping...")
            scraper.run_once()
    except EOFError:
        # Automatischer Modus wenn keine Eingabe möglich
        print("Automatischer Modus: Starte einmaligen Scraping...")
        scraper.run_once()

if __name__ == "__main__":
    main()
