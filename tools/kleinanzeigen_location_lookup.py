#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Kleinanzeigen Location-ID Resolver
----------------------------------
Automatisches Abklappern aller Location-IDs und Speicherung als Key-Value-Paare.
Gibt für eine Liste von Location-IDs (lXXXX) den "PLZ Ort"-String zurück,
indem die Suchseite geladen und das Eingabefeld #site-search-area ausgelesen wird.

Beispiel-URL-Template (nur die ID wird ersetzt):
https://www.kleinanzeigen.de/s-wohnung-mieten/nordhorn/anzeige:angebote/c203l{lid}r10+wohnung_mieten%2C

Nutzung:
    python kleinanzeigen_location_lookup.py --auto-range 3000 5000
    python kleinanzeigen_location_lookup.py --ids 3014 3015 333 9409
    python kleinanzeigen_location_lookup.py --range 3000 3050
    python kleinanzeigen_location_lookup.py --ids 3014 -o mapping.json --format json

Ausgabe:
    JSON: {"3014": "PLZ Ort", "3015": "PLZ Ort", ...}
    CSV: lid,display_value,http_status,note

Hinweise:
- Das Skript setzt einen gängigen User-Agent und wartet standardmäßig 0.7s zwischen Requests.
- Falls die Seite ein Bot-Blocking liefert (403/429), wird wiederholt und am Ende ein Fehler vermerkt.
- Kleinanzeigen kann sein HTML ändern; passe ggf. den CSS-Selector an (default: input#site-search-area[value]).
- Mit --auto-range werden automatisch alle IDs in einem Bereich abgeklappert.
"""

import argparse
import csv
import json
import random
import sys
import time
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Iterable, List, Tuple, Optional, Dict
import os

import requests
from bs4 import BeautifulSoup

BASE_URL_TEMPLATE = "https://www.kleinanzeigen.de/s-wohnung-mieten/nordhorn/anzeige:angebote/c203l{lid}r10+wohnung_mieten%2C"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
    "Accept-Language": "de-DE,de;q=0.9,en;q=0.8",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
    "Cache-Control": "no-cache",
    "Pragma": "no-cache",
}

def fetch_location_value(lid: int, timeout: float = 20.0, max_retries: int = 3, session: Optional[requests.Session] = None) -> Tuple[Optional[str], int, str]:
    """
    Lädt die Suchseite für die gegebene Location-ID und versucht, den "value" des Inputs #site-search-area zu extrahieren.
    Rückgabe: (display_value|None, http_status_code, note)
    """
    url = BASE_URL_TEMPLATE.format(lid=lid)
    sess = session or requests.Session()
    status = 0
    last_err = ""
    for attempt in range(1, max_retries + 1):
        try:
            resp = sess.get(url, headers=HEADERS, timeout=timeout, allow_redirects=True)
            status = resp.status_code
            # Bei Rate-Limits/Blocks kurzer Backoff
            if status in (403, 429, 503):
                last_err = f"http {status}"
                time.sleep(1.5 * attempt)
                continue

            resp.raise_for_status()
            # Explizit UTF-8 Encoding für korrekte Umlaut-Behandlung
            resp.encoding = 'utf-8'
            soup = BeautifulSoup(resp.text, "html.parser")

            # Primärer Selector: value im Suchfeld oben
            inp = soup.select_one('input#site-search-area[value]')
            if inp and inp.has_attr("value"):
                val = inp["value"].strip()
                if val:
                    return val, status, "ok"

            # Fallback: data-attribute oder alternative IDs (falls das Markup sich ändert)
            # Suche nach einem input mit name="locationStr"
            inp2 = soup.find("input", {"name": "locationStr"})
            if inp2 and inp2.get("value"):
                val = inp2["value"].strip()
                if val:
                    return val, status, "ok (fallback name=locationStr)"
            
            # Als weiterer Fallback: versuche den Seitentitel zu lesen
            title = soup.title.string.strip() if soup.title and soup.title.string else ""
            if title:
                return None, status, f"no input value; page title='{title[:60]}'"

            last_err = "selector not found"
        except requests.RequestException as e:
            last_err = f"req error: {e.__class__.__name__}: {e}"
            time.sleep(1.2 * attempt)

    return None, status, last_err or "unknown error"

def save_key_value_pairs(data: Dict[str, str], output_file: str, format_type: str = "json") -> None:
    """
    Speichert die Key-Value-Paare in verschiedenen Formaten.
    """
    if format_type.lower() == "json":
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    elif format_type.lower() == "csv":
        with open(output_file, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["location_id", "location_name"])
            for key, value in data.items():
                writer.writerow([key, value])
    else:
        raise ValueError(f"Unbekanntes Format: {format_type}")

def process_single_id(lid: int, max_retries: int = 3) -> Tuple[int, Optional[str], int, str]:
    """
    Verarbeitet eine einzelne ID und gibt das Ergebnis zurück.
    """
    session = requests.Session()
    session.headers.update(HEADERS)
    
    value, status, note = fetch_location_value(lid, max_retries=max_retries, session=session)
    
    if value and status == 200:
        clean_value = value.encode('utf-8').decode('utf-8')
        return lid, clean_value, status, note
    else:
        return lid, None, status, note

def parallel_scan_range(start_id: int, end_id: int, max_workers: int = 10, 
                       max_retries: int = 3) -> Dict[str, str]:
    """
    Paralleles Abklappern aller IDs in einem Bereich mit mehreren Workern.
    """
    results = {}
    total_ids = abs(end_id - start_id) + 1
    step = 1 if end_id >= start_id else -1
    id_list = list(range(start_id, end_id + step, step))
    
    print(f"Starte paralleles Abklappern von ID {start_id} bis {end_id} ({total_ids} IDs)...")
    print(f"Verwende {max_workers} parallele Worker...")
    
    completed = 0
    lock = threading.Lock()
    
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        # Alle Tasks starten
        future_to_id = {executor.submit(process_single_id, lid, max_retries): lid for lid in id_list}
        
        for future in as_completed(future_to_id):
            lid, value, status, note = future.result()
            completed += 1
            
            with lock:
                if value and status == 200:
                    results[str(lid)] = value
                    print(f"[{completed:4d}/{total_ids:4d}] ID {lid}: [OK] {value}")
                else:
                    print(f"[{completed:4d}/{total_ids:4d}] ID {lid}: [FAIL] {note}")
    
    print(f"\nAbgeschlossen! {len(results)} von {total_ids} IDs erfolgreich aufgelöst.")
    return results

def auto_scan_range(start_id: int, end_id: int, session: requests.Session, 
                   sleep_time: float = 0.7, max_retries: int = 3) -> Dict[str, str]:
    """
    Automatisches Abklappern aller IDs in einem Bereich und Sammeln der Ergebnisse.
    """
    results = {}
    total_ids = abs(end_id - start_id) + 1
    step = 1 if end_id >= start_id else -1
    
    print(f"Starte automatisches Abklappern von ID {start_id} bis {end_id} ({total_ids} IDs)...")
    
    for i, lid in enumerate(range(start_id, end_id + step, step), 1):
        print(f"[{i:4d}/{total_ids:4d}] Verarbeite ID {lid}...", end=" ", flush=True)
        
        value, status, note = fetch_location_value(lid, max_retries=max_retries, session=session)
        
        if value and status == 200:
            # Sicherstellen, dass Umlaute korrekt behandelt werden
            clean_value = value.encode('utf-8').decode('utf-8')
            results[str(lid)] = clean_value
            print(f"[OK] {clean_value}")
        else:
            print(f"[FAIL] {note}")
        
        # Zufällige leichte Streuung für natürlichere Requests
        time.sleep(max(0.0, sleep_time + random.uniform(-0.15, 0.25)))
    
    print(f"\nAbgeschlossen! {len(results)} von {total_ids} IDs erfolgreich aufgelöst.")
    return results

def iter_ids_from_args(ids: List[int], range_tuple: Optional[Tuple[int, int]]) -> Iterable[int]:
    if ids:
        for lid in ids:
            yield lid
    if range_tuple:
        start, end = range_tuple
        step = 1 if end >= start else -1
        for lid in range(start, end + step, step):
            yield lid

def main(argv: List[str]) -> int:
    ap = argparse.ArgumentParser(description="Kleinanzeigen Location-ID Resolver")
    ap.add_argument("--ids", type=int, nargs="*", help="Explizite Location-IDs (z. B. 3014 3015 333)")
    ap.add_argument("--range", type=int, nargs=2, metavar=("START", "END"), help="Bereich von IDs (inklusive)")
    ap.add_argument("--auto-range", type=int, nargs=2, metavar=("START", "END"), 
                   help="Automatisches Abklappern aller IDs im Bereich (inklusive)")
    ap.add_argument("--parallel", type=int, nargs=2, metavar=("START", "END"), 
                   help="Paralleles Abklappern aller IDs im Bereich (schneller)")
    ap.add_argument("-o", "--output", type=str, default="kleinanzeigen_locations.json", 
                   help="Pfad für Ausgabedatei (default: %(default)s)")
    ap.add_argument("--format", type=str, choices=["json", "csv"], default="json", 
                   help="Ausgabeformat (default: %(default)s)")
    ap.add_argument("--workers", type=int, default=10, help="Anzahl paralleler Worker (default: %(default)s)")
    ap.add_argument("--sleep", type=float, default=0.5, help="Sekunden zwischen Requests (default: %(default)s)")
    ap.add_argument("--retries", type=int, default=3, help="Max. Wiederholungen pro ID (default: %(default)s)")
    args = ap.parse_args(argv)

    if not args.ids and not args.range and not args.auto_range and not args.parallel:
        ap.error("Gib entweder --ids, --range, --auto-range oder --parallel an. Beispiel: --parallel 0 30329")

    # JSON-Datei direkt neben dem Script speichern
    if args.output == "kleinanzeigen_locations.json":
        script_dir = os.path.dirname(os.path.abspath(__file__))
        args.output = os.path.join(script_dir, "kleinanzeigen_locations.json")

    sess = requests.Session()
    sess.headers.update(HEADERS)

    # Paralleles Abklappern (empfohlen für große Bereiche)
    if args.parallel:
        start_id, end_id = args.parallel
        results = parallel_scan_range(start_id, end_id, args.workers, args.retries)
        save_key_value_pairs(results, args.output, args.format)
        print(f"Fertig. {args.format.upper()}-Datei geschrieben: {args.output}")
        return 0

    # Automatisches Abklappern (sequenziell)
    if args.auto_range:
        start_id, end_id = args.auto_range
        results = auto_scan_range(start_id, end_id, sess, args.sleep, args.retries)
        save_key_value_pairs(results, args.output, args.format)
        print(f"Fertig. {args.format.upper()}-Datei geschrieben: {args.output}")
        return 0

    # Normale Verarbeitung für einzelne IDs oder Bereiche
    ids_iter = list(dict.fromkeys(iter_ids_from_args(args.ids or [], tuple(args.range) if args.range else None)))
    if not ids_iter:
        print("Keine IDs nach Filterung.", file=sys.stderr)
        return 2

    if args.format == "json":
        # JSON-Format: Key-Value-Paare
        results = {}
        for lid in ids_iter:
            value, status, note = fetch_location_value(lid, max_retries=args.retries, session=sess)
            if value and status == 200:
                results[str(lid)] = value
            time.sleep(max(0.0, args.sleep + random.uniform(-0.15, 0.25)))
        
        save_key_value_pairs(results, args.output, "json")
        print(f"Fertig. JSON-Datei geschrieben: {args.output}")
    else:
        # CSV-Format: Detaillierte Ausgabe
        with open(args.output, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["lid", "display_value", "http_status", "note"])

            for lid in ids_iter:
                value, status, note = fetch_location_value(lid, max_retries=args.retries, session=sess)
                writer.writerow([lid, value or "", status, note])
                time.sleep(max(0.0, args.sleep + random.uniform(-0.15, 0.25)))

        print(f"Fertig. CSV-Datei geschrieben: {args.output}")
    
    return 0

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
