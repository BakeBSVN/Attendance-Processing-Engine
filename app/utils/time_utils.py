from __future__ import annotations

from datetime import datetime, time
from typing import Optional


def parse_time_cell(value: object) -> Optional[datetime]:
    """
    Parse a value coming from an Excel cell into a datetime.

    Returns None for empty/invalid values instead of raising.
    """
    if value is None:
        return None

    if isinstance(value, datetime):
        return value

    if isinstance(value, str):
        text = value.strip()
        if not text:
            return None
        for fmt in ("%H:%M", "%H:%M:%S"):
            try:
                today = datetime.today()
                parsed_time = datetime.strptime(text, fmt).time()
                return datetime.combine(today.date(), parsed_time)
            except ValueError:
                continue
        return None

    return None


def time_in_range(target: time, start: time, end: time) -> bool:
    """Return True if target is within [start, end)."""
    return start <= target < end

