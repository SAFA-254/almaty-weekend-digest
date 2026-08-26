"""Парсер афиши на выходные с sxodim.com.

Страница /almaty/events/weekend отдаётся сервером уже с готовыми карточками,
поэтому обычного requests + BeautifulSoup достаточно.

Карточка на сайте выглядит так (упрощённо):
    <a href="/almaty/event/koncert-dora-v-almaty">Концерт Dora в Алматы</a>
    ... от 22 000 тенге, 20 сентября в 19:00, Motor Club, пр. Назарбаева, 50

Парсер не привязан к CSS-классам (они у сайта меняются): он ищет ссылки вида
/{city}/event/{slug} и для каждой берёт заголовок + строку с ценой/датой/местом.
Если разметка сильно изменится — правьте _EVENT_HREF и _DETAIL_RE ниже.
"""
from __future__ import annotations

import re

import requests
from bs4 import BeautifulSoup

from .models import Event

BASE = "https://sxodim.com"
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
    ),
    "Accept-Language": "ru,en;q=0.9",
}

_EVENT_HREF = re.compile(r"^/[a-z-]+/event/[a-z0-9-]+/?$")
# строка деталей начинается с цены: "от 22 000 тенге, <дата>, <место>"
# либо "4000 теңгеден бастап, ..." (каз.), либо "бесплатно, ...".
_DETAIL_RE = re.compile(
    r"(?:от\s+)?\d[\d\s]*(?:тенге|теңге[а-яё]*)[^\n]*|бесплатно[^\n]*",
    re.IGNORECASE,
)
_DATE_IN_DETAIL = re.compile(
    r"\d{1,2}\s+[А-Яа-яЁёҚқ]+", re.IGNORECASE
)


def fetch(city: str = "almaty", limit: int = 12, timeout: int = 20) -> list[Event]:
    url = f"{BASE}/{city}/events/weekend"
    r = requests.get(url, headers=HEADERS, timeout=timeout)
    r.raise_for_status()
    return parse(r.text, city=city, limit=limit)


def parse(html: str, city: str = "almaty", limit: int = 12) -> list[Event]:
    soup = BeautifulSoup(html, "html.parser")
    events: dict[str, Event] = {}

    for a in soup.find_all("a", href=True):
        href = a["href"].split("?")[0]
        if not _EVENT_HREF.match(href):
            continue
        # заголовок = осмысленный текст ссылки (не "Билеты", не пусто)
        title = a.get_text(strip=True)
        if not title or title.lower() in {"билеты", "билет", "подробнее"}:
            continue
        slug = href.rstrip("/").rsplit("/", 1)[-1]
        if slug in events:
            continue

        detail = _extract_detail(a)
        events[slug] = Event(
            title=title,
            url=BASE + href if href.startswith("/") else href,
            source="sxodim",
            detail=detail,
        )
        if len(events) >= limit:
            break

    return list(events.values())


def _extract_detail(anchor) -> str:
    """Ищем в родительской карточке строку с ценой/датой/местом."""
    node = anchor
    for _ in range(5):  # поднимаемся вверх максимум на 5 уровней
        node = node.parent
        if node is None:
            break
        text = node.get_text(" ", strip=True)
        m = _DETAIL_RE.search(text)
        if m and _DATE_IN_DETAIL.search(m.group(0)):
            return re.sub(r"\s+", " ", m.group(0)).strip(" ,")
    return ""
