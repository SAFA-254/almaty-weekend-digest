"""Сборка текста дайджеста для Telegram (HTML parse_mode)."""
from __future__ import annotations

from datetime import date

from .models import Event, format_weekend_range

TG_LIMIT = 4096


def build_message(
    weather_lines: list[str],
    sxodim_events: list[Event],
    ticketon_events: list[Event],
    today: date | None = None,
) -> str:
    rng = format_weekend_range(today)
    parts: list[str] = [f"\U0001f5d3 <b>Афиша на выходные — Алматы</b>\n<i>{rng}</i>"]

    if weather_lines:
        parts.append("<b>Погода</b>\n" + "\n".join(weather_lines))

    if sxodim_events:
        body = "\n".join(e.line() for e in sxodim_events)
        parts.append(f"<b>События</b> <i>(sxodim)</i>\n{body}")

    if ticketon_events:
        body = "\n".join(e.line() for e in ticketon_events)
        parts.append(f"<b>Билеты</b> <i>(ticketon)</i>\n{body}")

    if not sxodim_events and not ticketon_events:
        parts.append("Событий не нашлось — проверьте парсеры или сайты вручную.")

    msg = "\n\n".join(parts)
    if len(msg) > TG_LIMIT:
        msg = msg[: TG_LIMIT - 20].rsplit("\n", 1)[0] + "\n…"
    return msg
