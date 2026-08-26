"""Общие модели и помощники по датам."""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, timedelta

# Русские названия месяцев -> номер месяца.
MONTHS = {
    "январ": 1, "феврал": 2, "март": 3, "апрел": 4, "ма": 5, "май": 5,
    "июн": 6, "июл": 7, "август": 8, "сентябр": 9, "октябр": 10,
    "ноябр": 11, "декабр": 12,
    # казахские, на всякий случай
    "қаңтар": 1, "ақпан": 2, "наурыз": 3, "сәуір": 4, "мамыр": 5,
    "маусым": 6, "шілде": 7, "тамыз": 8, "қыркүйек": 9, "қазан": 10,
    "қараша": 11, "желтоқсан": 12,
}

MONTH_SHORT = {
    1: "янв", 2: "фев", 3: "мар", 4: "апр", 5: "мая", 6: "июн",
    7: "июл", 8: "авг", 9: "сен", 10: "окт", 11: "ноя", 12: "дек",
}

# Регэксп для "29 августа" / "1 сентября" и т.п.
_DATE_RE = re.compile(
    r"(\d{1,2})\s+([А-Яа-яЁёҚқА-Яа-я]+)", re.IGNORECASE
)


@dataclass
class Event:
    """Одно событие из любого источника."""
    title: str
    url: str
    source: str
    detail: str = ""          # готовая строка: цена/дата/место (как на сайте)
    when: str = ""            # распознанные дата/время, если удалось

    def line(self) -> str:
        """HTML-строка для Telegram."""
        head = f'• <a href="{self.url}">{_esc(self.title)}</a>'
        tail = self.when or self.detail
        return f"{head}\n  <i>{_esc(tail)}</i>" if tail else head


def _esc(s: str) -> str:
    return (s or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def weekend_dates(today: date | None = None) -> list[date]:
    """Ближайшие суббота и воскресенье.

    Если сегодня уже сб/вс — берём текущие выходные, иначе ближайшие.
    """
    today = today or date.today()
    # weekday(): Пн=0 ... Сб=5, Вс=6
    days_to_sat = (5 - today.weekday()) % 7
    saturday = today + timedelta(days=days_to_sat)
    sunday = saturday + timedelta(days=1)
    # если сегодня воскресенье, days_to_sat=6 -> уводит на след. неделю; поправим
    if today.weekday() == 6:
        saturday = today - timedelta(days=1)
        sunday = today
    return [saturday, sunday]


def weekend_daymonth(today: date | None = None) -> set[tuple[int, int]]:
    """Множество (день, месяц) для выходных — для фильтра событий по тексту."""
    return {(d.day, d.month) for d in weekend_dates(today)}


def text_hits_weekend(text: str, today: date | None = None) -> bool:
    """Есть ли в тексте дата, попадающая на ближайшие выходные."""
    wanted = weekend_daymonth(today)
    for day_str, month_word in _DATE_RE.findall(text):
        month = _month_from_word(month_word.lower())
        if month and (int(day_str), month) in wanted:
            return True
    return False


def _month_from_word(word: str) -> int | None:
    for stem, num in MONTHS.items():
        if word.startswith(stem):
            return num
    return None


def format_weekend_range(today: date | None = None) -> str:
    sat, sun = weekend_dates(today)
    if sat.month == sun.month:
        return f"{sat.day}\u2013{sun.day} {MONTH_SHORT[sun.month]}"
    return f"{sat.day} {MONTH_SHORT[sat.month]} \u2013 {sun.day} {MONTH_SHORT[sun.month]}"
