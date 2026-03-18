from __future__ import annotations

from datetime import date, datetime

import pytest

from app.models.shift import Shift, ShiftType
from app.services.payroll_calculator import (
    CONTINUOUS_SHIFT_ALLOWANCE,
    NIGHT_TO_MORNING_ALLOWANCE,
    PayrollCalculator,
)


def _shift(
    employee: str,
    day: date,
    shift_type: ShiftType,
    start: datetime,
    end: datetime,
    hours: float,
) -> Shift:
    return Shift(
        employee_name=employee,
        day=day,
        shift_type=shift_type,
        check_in=start,
        check_out=end,
        hours_worked=hours,
        issues=[],
    )


def test_late_penalty_applied_after_tolerance() -> None:
    calc = PayrollCalculator()
    d = date(2024, 1, 1)
    morning = _shift(
        "Alice",
        d,
        ShiftType.MORNING,
        datetime(2024, 1, 1, 6, 20),
        datetime(2024, 1, 1, 12, 0),
        hours=5.67,
    )
    result = calc.calculate(
        {"Alice": {d: [morning]}},
        {"Alice": 10_000.0},
    )[0]
    # 10 minutes late * 1000 VND
    assert result.total_penalty == 10_000


def test_late_penalty_not_applied_for_afternoon_shift() -> None:
    calc = PayrollCalculator()
    d = date(2024, 1, 1)
    afternoon = _shift(
        "Alice",
        d,
        ShiftType.AFTERNOON,
        datetime(2024, 1, 1, 12, 45),
        datetime(2024, 1, 1, 17, 30),
        hours=4.75,
    )
    result = calc.calculate(
        {"Alice": {d: [afternoon]}},
        {"Alice": 10_000.0},
    )[0]
    assert result.total_penalty == 0


def test_continuous_two_shifts_gets_allowance() -> None:
    calc = PayrollCalculator()
    d = date(2024, 1, 1)
    morning = _shift(
        "Bob",
        d,
        ShiftType.MORNING,
        datetime(2024, 1, 1, 6, 1),
        datetime(2024, 1, 1, 12, 30),
        hours=6.5,
    )
    afternoon = _shift(
        "Bob",
        d,
        ShiftType.AFTERNOON,
        datetime(2024, 1, 1, 12, 30),
        datetime(2024, 1, 1, 17, 30),
        hours=5.0,
    )
    result = calc.calculate(
        {"Bob": {d: [morning, afternoon]}},
        {"Bob": 10_000.0},
    )[0]
    assert result.total_allowance >= CONTINUOUS_SHIFT_ALLOWANCE


def test_night_to_morning_allowance() -> None:
    calc = PayrollCalculator()
    d1 = date(2024, 1, 1)
    d2 = date(2024, 1, 2)
    night = _shift(
        "Carol",
        d1,
        ShiftType.NIGHT,
        datetime(2024, 1, 1, 17, 30),
        datetime(2024, 1, 2, 6, 0),
        hours=12.5,
    )
    morning = _shift(
        "Carol",
        d2,
        ShiftType.MORNING,
        datetime(2024, 1, 2, 6, 0),
        datetime(2024, 1, 2, 12, 0),
        hours=6.0,
    )

    result = calc.calculate(
        {"Carol": {d1: [night], d2: [morning]}},
        {"Carol": 10_000.0},
    )[0]
    assert result.total_allowance >= NIGHT_TO_MORNING_ALLOWANCE


def test_calculate_raises_when_employee_rate_missing() -> None:
    calc = PayrollCalculator()
    d = date(2024, 1, 1)
    morning = _shift(
        "Alice",
        d,
        ShiftType.MORNING,
        datetime(2024, 1, 1, 6, 0),
        datetime(2024, 1, 1, 12, 0),
        hours=6.0,
    )

    with pytest.raises(ValueError, match="Missing hourly rate for Alice"):
        calc.calculate({"Alice": {d: [morning]}}, {})


def test_calculate_raises_when_employee_rate_invalid() -> None:
    calc = PayrollCalculator()
    d = date(2024, 1, 1)
    morning = _shift(
        "Alice",
        d,
        ShiftType.MORNING,
        datetime(2024, 1, 1, 6, 0),
        datetime(2024, 1, 1, 12, 0),
        hours=6.0,
    )

    with pytest.raises(ValueError, match="Invalid hourly rate for Alice"):
        calc.calculate({"Alice": {d: [morning]}}, {"Alice": 0.0})


def test_assumed_checkin_has_no_late_penalty() -> None:
    calc = PayrollCalculator()
    d = date(2024, 1, 1)
    morning = _shift(
        "Alice",
        d,
        ShiftType.MORNING,
        datetime(2024, 1, 1, 6, 30),
        datetime(2024, 1, 1, 12, 0),
        hours=5.5,
    )
    morning.assumed_check_in = True
    result = calc.calculate(
        {"Alice": {d: [morning]}},
        {"Alice": 10_000.0},
    )[0]
    assert result.total_penalty == 0


def test_holiday_multiplier_applies_only_to_hourly_salary() -> None:
    calc = PayrollCalculator()
    d = date(2024, 1, 1)
    shift = _shift(
        "Alice",
        d,
        ShiftType.AFTERNOON,
        datetime(2024, 1, 1, 12, 30),
        datetime(2024, 1, 1, 17, 30),
        hours=5.0,
    )
    result = calc.calculate(
        {"Alice": {d: [shift]}},
        {"Alice": 20_000.0},
        holiday_multipliers={1: 1.5},
    )[0]
    assert result.total_salary == pytest.approx(150_000)


def test_advance_is_stored_on_employee_summary() -> None:
    calc = PayrollCalculator()
    d = date(2024, 1, 1)
    shift = _shift(
        "Alice",
        d,
        ShiftType.AFTERNOON,
        datetime(2024, 1, 1, 12, 30),
        datetime(2024, 1, 1, 17, 30),
        hours=5.0,
    )
    result = calc.calculate(
        {"Alice": {d: [shift]}},
        {"Alice": 20_000.0},
        advances={"Alice": 25_000},
    )[0]
    assert result.advance == 25_000


