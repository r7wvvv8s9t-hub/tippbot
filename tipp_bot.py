#!/usr/bin/env python3
"""
Telegram-Tipperinnerung für die Bundesliga (Einmal-Lauf für GitHub Actions).
Wird täglich gestartet, prüft den Spielplan und sendet um 11 Uhr (deutsche Zeit)
eine Erinnerung, wenn der erste Anpfiff eines Spieltags in den nächsten
24 Stunden liegt. Ist es beim Start noch vor 11 Uhr, wartet das Skript bis
11 Uhr. Pro Spieltag wird nur eine Nachricht verschickt.

Daten: OpenLigaDB (kostenlos, kein API-Key nötig)

Umgebungsvariablen:
  BOT_TOKEN   Token von @BotFather
  CHAT_ID     ID der Gruppe (negative Zahl)
  LEAD_HOURS  optional, Zeitfenster vor Anpfiff in Stunden (Standard: 24)
  SEND_HOUR   optional, Uhrzeit (deutsche Zeit) zum Senden (Standard: 11)
  TIPP_LINK   optional, Link zur Kicktipp-Tipprunde
"""
import json
import os
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import requests

BOT_TOKEN = os.environ["BOT_TOKEN"]
CHAT_ID = os.environ["CHAT_ID"]
LEAD = timedelta(hours=float(os.environ.get("LEAD_HOURS") or "24"))
SEND_HOUR = int(os.environ.get("SEND_HOUR") or "11")
TIPP_LINK = os.environ.get("TIPP_LINK", "")
LEAGUE = "bl1"  # 1. Bundesliga
TZ = ZoneInfo("Europe/Berlin")
STATE_FILE = Path(__file__).with_name("sent.json")


def season(now: datetime) -> int:
    # Saison 2026/27 heißt bei OpenLigaDB "2026"
    return now.year if now.month >= 7 else now.year - 1


def fetch_matches(year: int) -> list:
    url = f"https://api.openligadb.de/getmatchdata/{LEAGUE}/{year}"
    r = requests.get(url, timeout=30)
    r.raise_for_status()
    return r.json()


def first_kickoffs(matches: list) -> dict:
    """Spieltag -> (erster Anstoß UTC, Paarung)"""
    result = {}
    for m in matches:
        ts = m.get("matchDateTimeUTC")
        if not ts:
            continue
        kick = datetime.fromisoformat(ts.replace("Z", "+00:00"))
        if kick.tzinfo is None:
            kick = kick.replace(tzinfo=timezone.utc)
        day = m["group"]["groupOrderID"]
        game = f'{m["team1"]["teamName"]} – {m["team2"]["teamName"]}'
        if day not in result or kick < result[day][0]:
            result[day] = (kick, game)
    return
