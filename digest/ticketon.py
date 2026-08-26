"""Парсер афиши с ticketon.kz (Freedom Ticketon).

ВАЖНО: ticketon — это SPA на React/Vite, данные тянутся с api-gw.ticketon.kz.
Иногда сервер отдаёт уже отрендеренный HTML (SSR для SEO) — тогда парсер ниже
работает. Если carт вернётся пусто, значит пришла «пустая оболочка» — см. блок
about API в README: надёжнее ходить в их JSON API напрямую.

Карточка (в отрендеренном виде) выглядит примерно так:
    <a href="/concerts/event/tckt2-...">
        Название18+Название 29 августа, 20:00 ул. ... От 5 100 ₸ ... От 6 000 ₸
    </a>

Мы фильтруем события по дате (только ближайшие выходные).
"""
from __future__ import annotations

import re
from datetime import date

import requests
from bs4 import BeautifulSoup

from .models import Event, text_hits_weekend

BASE = "https://ticketon.kz"
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
    ),
    "Accept-Language": "ru,en;q=0.9",
}

_EVENT_HREF = re.compile(r"^/[a-z0-9-]+/event/[a-z0-9-]+/?$")
_DATE_TIME = re.compile(r"\d{1,2}\s+[А-Яа-яЁё]+,?\s*\d{1,2}:\d{2}")
_PRICE = re.compile(r"От\s*[\d\s]+\u20b8")  # ₸
_AGE = re.compile(r"\d{1,2}\+")


def fetch(city: str = "almaty", limit: int = 12, timeout: int = 20,
          today: date | None = None) -> list[Event]:
    url = f"{BASE}/{city}"
    r = requests.get(url, headers=HEADERS, timeout=timeout)
    r.raise_for_status()
    return parse(r.text, limit=limit, today=today)


def parse(html: str, limit: int = 12, today: date | None = None) -> list[Event]:
    soup = BeautifulSoup(html, "html.parser")
    events: dict[str, Event] = {}

    for a in soup.find_all("a", href=True):
        href = a["href"].split("?")[0]
        if not _EVENT_HREF.match(href):
            continue
        slug = href.rstrip("/").rsplit("/", 1)[-1]
        if slug in events:
            continue

        raw = a.get_text(" ", strip=True)
        raw = re.sub(r"\s+", " ", raw)

        # только выходные
        if not text_hits_weekend(raw, today):
            continue

        when_m = _DATE_TIME.search(raw)
        price_m = _PRICE.findall(raw)  # обычно два: со скидкой и полная
        title = _clean_title(raw)
        if not title:
            continue

        when_parts = []
        if when_m:
            when_parts.append(when_m.group(0))
        if price_m:
            when_parts.append(price_m[-1])  # полная цена

        events[slug] = Event(
            title=title,
            url=BASE + href,
            source="ticketon",
            when=" \u00b7 ".join(when_parts),
        )
        if len(events) >= limit:
            break

    return list(events.values())


def _clean_title(raw: str) -> str:
    """Из '18+Название 29 августа...' достаём 'Название'."""
    # обрезаем всё от даты и дальше
    cut = _DATE_TIME.split(raw)[0]
    cut = _AGE.sub("", cut)
    cut = _PRICE.sub("", cut)
    # на ticketon заголовок часто дублируется — берём первую половину
    cut = cut.strip(" .·-")
    if not cut:
        return ""
    half = cut[: len(cut) // 2].strip()
    # если ровно дублируется — half и есть заголовок
    if half and cut.startswith(half) and len(half) > 3:
        return half
    return cut.strip()
