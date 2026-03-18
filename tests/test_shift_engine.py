from __future__ import annotations

from datetime import date, datetime

import pytest

from app.models.shift import AttendanceEvent, ShiftIssue, ShiftType
from app.services.shift_engine import ShiftEngine


def _dt(h: int, m: int) -> datetime:
    return datetime(2024, 1, 1, h, m)


def test_normal_shift_reconstruction_pairs_in_and_out() -> None:
    engine = ShiftEngine()
    events = [
        AttendanceEvent("Alice", date(2024, 1, 1), _dt(6, 0)),
        AttendanceEvent("Alice", date(2024, 1, 1), _dt(12, 0)),
    ]

    result = engine.reconstruct_shifts(events)
    shifts = result["Alice"][date(2024, 1, 1)]
    assert len(shifts) == 1
    shift = shifts[0]
    assert shift.shift_type is ShiftType.MORNING
    assert shift.check_in.time().hour == 6
    assert shift.check_out.time().hour == 12


def test_single_timestamp_is_marked_ambiguous() -> None:
    engine = ShiftEngine()
    events = [
        AttendanceEvent("Bob", date(2024, 1, 1), _dt(6, 8)),
    ]

    result = engine.reconstruct_shifts(events)
    shift = result["Bob"][date(2024, 1, 1)][0]
    assert ShiftIssue.AMBIGUOUS in shift.issues
    assert shift.check_out is None
    assert shift.hours_worked == 0.0


def test_missing_morning_checkout_is_assumed_to_noon() -> None:
    engine = ShiftEngine()
    events = [
        AttendanceEvent("Bob", date(2024, 1, 1), _dt(6, 8)),
        AttendanceEvent("Bob", date(2024, 1, 1), _dt(17, 31)),
        AttendanceEvent("Bob", date(2024, 1, 1), _dt(22, 15)),
    ]

    result = engine.reconstruct_shifts(events)
    shifts = result["Bob"][date(2024, 1, 1)]
    assert ShiftIssue.MISSING_CHECK_OUT in shifts[0].issues
    assert shifts[0].check_out is not None
    assert shifts[0].check_out.time().hour == 12
    assert shifts[0].check_out.time().minute == 0


def test_missing_morning_checkin_is_assumed_to_0630() -> None:
    engine = ShiftEngine()
    events = [
        AttendanceEvent("Bob", date(2024, 1, 1), _dt(12, 29)),
        AttendanceEvent("Bob", date(2024, 1, 1), _dt(17, 31)),
        AttendanceEvent("Bob", date(2024, 1, 1), _dt(22, 15)),
    ]

    result = engine.reconstruct_shifts(events)
    shifts = result["Bob"][date(2024, 1, 1)]
    assert ShiftIssue.MISSING_CHECK_IN in shifts[0].issues
    assert shifts[0].check_in is not None
    assert shifts[0].check_in.time().hour == 6
    assert shifts[0].check_in.time().minute == 30
    assert shifts[0].hours_worked > 0


def test_pairs_cross_midnight_as_overnight_shift() -> None:
    engine = ShiftEngine()
    events = [
        AttendanceEvent("Bob", date(2024, 1, 1), _dt(21, 39)),
        AttendanceEvent("Bob", date(2024, 1, 1), _dt(0, 37)),
    ]

    result = engine.reconstruct_shifts(events)
    shift = result["Bob"][date(2024, 1, 1)][0]
    assert shift.shift_type is ShiftType.NIGHT
    assert shift.hours_worked == pytest.approx(2 + 58 / 60)
    assert shift.check_out.date().day == 2


def test_sequential_pairs_are_not_merged_into_single_span() -> None:
    engine = ShiftEngine()
    events = [
        AttendanceEvent("Bob", date(2024, 1, 1), _dt(12, 39)),
        AttendanceEvent("Bob", date(2024, 1, 1), _dt(17, 29)),
        AttendanceEvent("Bob", date(2024, 1, 1), _dt(21, 39)),
        AttendanceEvent("Bob", date(2024, 1, 1), _dt(0, 37)),
    ]

    result = engine.reconstruct_shifts(events)
    shifts = result["Bob"][date(2024, 1, 1)]
    assert len(shifts) == 2
    assert shifts[0].shift_type is ShiftType.AFTERNOON
    assert shifts[1].shift_type is ShiftType.NIGHT


def test_pre_morning_checkin_is_classified_as_extra() -> None:
    engine = ShiftEngine()
    events = [
        AttendanceEvent("Alice", date(2024, 1, 1), datetime(2024, 1, 1, 5, 30)),
        AttendanceEvent("Alice", date(2024, 1, 1), datetime(2024, 1, 1, 6, 0)),
    ]

    result = engine.reconstruct_shifts(events)
    shift = result["Alice"][date(2024, 1, 1)][0]
    assert shift.shift_type is ShiftType.EXTRA

