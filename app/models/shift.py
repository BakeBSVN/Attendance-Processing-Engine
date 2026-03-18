from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from enum import Enum, auto
from typing import List, Optional


class ShiftType(Enum):
    MORNING = auto()
    AFTERNOON = auto()
    NIGHT = auto()
    EXTRA = auto()


class ShiftIssue(Enum):
    MISSING_CHECK_IN = auto()
    MISSING_CHECK_OUT = auto()
    AMBIGUOUS = auto()
    IMPOSSIBLE_SEQUENCE = auto()


@dataclass(slots=True)
class AttendanceEvent:
    employee_name: str
    day: date
    timestamp: datetime
    employee_id: str | None = None
    sequence: int = -1


@dataclass(slots=True)
class Shift:
    employee_name: str
    day: date
    shift_type: ShiftType
    check_in: Optional[datetime]
    check_out: Optional[datetime]
    hours_worked: float
    # True when check-in/check-out was inferred from business fallback rules.
    assumed_check_in: bool = False
    assumed_check_out: bool = False
    issues: List[ShiftIssue] = field(default_factory=list)


@dataclass(slots=True)
class DaySummary:
    employee_name: str
    day: date
    shifts: List[Shift]
    total_hours: float
    salary: float
    allowance: int
    penalty: int


@dataclass(slots=True)
class EmployeeSummary:
    employee_name: str
    hourly_rate: float
    days: List[DaySummary]
    total_hours: float
    total_salary: float
    total_allowance: int
    total_penalty: int
    advance: int = 0


NIGHT_SHIFT_CUTOFF: time = time(22, 0)
MORNING_START: time = time(6, 0)
MORNING_END: time = time(12, 30)
AFTERNOON_START: time = time(12, 30)
AFTERNOON_END: time = time(17, 30)
NIGHT_START: time = time(17, 30)


def duration_hours(start: datetime, end: datetime) -> float:
    """Compute duration in hours between two datetimes."""
    delta: timedelta = end - start
    return max(delta.total_seconds(), 0) / 3600.0

