#!/usr/bin/env python3
"""Точка входа: собирает погоду + события и шлёт дайджест в Telegram.

Запуск локально:
    export TELEGRAM_TOKEN=...  CHAT_ID=...
    python main.py                # отправит в Telegram
    python main.py --dry-run      # только напечатает в консоль
"""
from __future__ import annotations

import argparse
import os
import sys

from digest import compose, sxodim, ticketon, weather
from digest.telegram import send

# Алматы
LAT = float(os.getenv("LAT", "43.2389"))
LON = float(os.getenv("LON", "76.8897"))
TZ = os.getenv("TZ_NAME", "Asia/Almaty")
CITY = os.getenv("CITY", "almaty")
MAX_EVENTS = int(os.getenv("MAX_EVENTS", "12"))


def collect() -> str:
    # Погода
    try:
        weather_lines = weather.weekend_weather(LAT, LON, TZ)
    except Exception as e:  # noqa: BLE001
        print(f"[weather] ошибка: {e}", file=sys.stderr)
        weather_lines = []

    # sxodim
    try:
        sx = sxodim.fetch(CITY, limit=MAX_EVENTS)
        print(f"[sxodim] найдено событий: {len(sx)}", file=sys.stderr)
    except Exception as e:  # noqa: BLE001
        print(f"[sxodim] ошибка: {e}", file=sys.stderr)
        sx = []

    # ticketon
    try:
        tk = ticketon.fetch(CITY, limit=MAX_EVENTS)
        print(f"[ticketon] найдено событий: {len(tk)}", file=sys.stderr)
    except Exception as e:  # noqa: BLE001
        print(f"[ticketon] ошибка: {e}", file=sys.stderr)
        tk = []

    return compose.build_message(weather_lines, sx, tk)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", help="печать в консоль, без отправки")
    args = ap.parse_args()

    message = collect()

    if args.dry_run:
        print(message)
        return 0

    token = os.getenv("TELEGRAM_TOKEN")
    chat_id = os.getenv("CHAT_ID")
    if not token or not chat_id:
        print("Нет TELEGRAM_TOKEN / CHAT_ID в окружении", file=sys.stderr)
        return 1

    resp = send(token, chat_id, message)
    print(f"[telegram] ok={resp.get('ok')}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
