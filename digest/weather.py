"""Погода на выходные через Open-Meteo (бесплатно, без ключа)."""
from __future__ import annotations

from datetime import date

import requests

from .models import MONTH_SHORT, weekend_dates

API = "https://api.open-meteo.com/v1/forecast"

# WMO weather code -> (эмодзи, описание)
WMO = {
    0: ("\u2600\ufe0f", "ясно"),
    1: ("\U0001f324\ufe0f", "малооблачно"),
    2: ("\u26c5", "переменная облачность"),
    3: ("\u2601\ufe0f", "пасмурно"),
    45: ("\U0001f32b\ufe0f", "туман"),
    48: ("\U0001f32b\ufe0f", "изморозь"),
    51: ("\U0001f326\ufe0f", "морось"),
    53: ("\U0001f326\ufe0f", "морось"),
    55: ("\U0001f326\ufe0f", "сильная морось"),
    61: ("\U0001f327\ufe0f", "небольшой дождь"),
    63: ("\U0001f327\ufe0f", "дождь"),
    65: ("\U0001f327\ufe0f", "сильный дождь"),
    66: ("\U0001f327\ufe0f", "ледяной дождь"),
    67: ("\U0001f327\ufe0f", "ледяной дождь"),
    71: ("\U0001f328\ufe0f", "небольшой снег"),
    73: ("\U0001f328\ufe0f", "снег"),
    75: ("\U0001f328\ufe0f", "сильный снег"),
    77: ("\U0001f328\ufe0f", "снежная крупа"),
    80: ("\U0001f326\ufe0f", "ливень"),
    81: ("\U0001f326\ufe0f", "ливень"),
    82: ("\U0001f327\ufe0f", "сильный ливень"),
    85: ("\U0001f328\ufe0f", "снегопад"),
    86: ("\U0001f328\ufe0f", "сильный снегопад"),
    95: ("\u26c8\ufe0f", "гроза"),
    96: ("\u26c8\ufe0f", "гроза с градом"),
    99: ("\u26c8\ufe0f", "гроза с градом"),
}

WEEKDAY = {5: "Сб", 6: "Вс", 0: "Пн", 1: "Вт", 2: "Ср", 3: "Чт", 4: "Пт"}


def weekend_weather(lat: float, lon: float, tz: str, today: date | None = None) -> list[str]:
    """Возвращает список строк с погодой на субботу и воскресенье."""
    params = {
        "latitude": lat,
        "longitude": lon,
        "timezone": tz,
        "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max",
        "forecast_days": 16,
    }
    r = requests.get(API, params=params, timeout=20)
    r.raise_for_status()
    daily = r.json()["daily"]

    by_date = {d: i for i, d in enumerate(daily["time"])}
    out: list[str] = []
    for d in weekend_dates(today):
        key = d.isoformat()
        if key not in by_date:
            continue
        i = by_date[key]
        code = daily["weather_code"][i]
        emoji, desc = WMO.get(code, ("\U0001f321\ufe0f", "—"))
        tmax = round(daily["temperature_2m_max"][i])
        tmin = round(daily["temperature_2m_min"][i])
        pop = daily["precipitation_probability_max"][i]
        pop_str = f", осадки {pop}%" if pop is not None else ""
        out.append(
            f"{WEEKDAY[d.weekday()]}, {d.day} {MONTH_SHORT[d.month]} — "
            f"{emoji} {desc}, +{tmax}°…+{tmin}°{pop_str}"
        )
    return out
