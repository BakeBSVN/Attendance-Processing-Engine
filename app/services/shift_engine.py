from __future__ import annotations

import logging
from collections import defaultdict
from datetime import date, datetime, time, timedelta
from typing import Dict, Iterable, List

from app.models.shift import (
    AFTERNOON_END,
    AFTERNOON_START,
    MORNING_END,
    MORNING_START,
    NIGHT_START,
    AttendanceEvent,
    Shift,
    ShiftIssue,
    ShiftType,
    duration_hours,
)

logger = logging.getLogger(__name__)

MISSING_CHECKIN_ASSUMED_TIME = time(6, 30)
MISSING_CHECKOUT_ASSUMED_TIME = time(12, 0)
NOON_AMBIGUOUS_WINDOW_START = time(11, 45)
NOON_AMBIGUOUS_WINDOW_END = time(12, 45)
ASSUMED_CHECKIN_SEQUENCE = -10_000_001
ASSUMED_CHECKOUT_SEQUENCE = -10_000_002


class ShiftEngine:
    """
    Responsible for reconstructing shifts from raw attendance timestamps.
    """

    def reconstruct_shifts(
        self,
        events: Iterable[AttendanceEvent],
    ) -> Dict[str, Dict[date, List[Shift]]]:
        """
        Reconstruct shifts by pairing sequential attendance timestamps.

        Timestamps are paired in arrival order per employee. This preserves
        the timekeeping system's sequential logs and supports split sessions
        such as afternoon + extra night work on the same day.
        """
        grouped: Dict[str, Dict[date, List[tuple[int, AttendanceEvent]]]] = defaultdict(
            lambda: defaultdict(list)
        )
        for index, event in enumerate(events):
            grouped[event.employee_name][event.day].append((index, event))

        result: Dict[str, Dict[date, List[Shift]]] = defaultdict(dict)
        for employee, events_by_day in grouped.items():
            for day, day_events in sorted(events_by_day.items(), key=lambda x: x[0]):
                ordered_events = [
                    item[1]
                    for item in sorted(
                        day_events,
                        key=lambda item: (
                            item[1].sequence if item[1].sequence >= 0 else item[0],
                            item[1].timestamp,
                        ),
                    )
                ]
                shifts = self._reconstruct_day(employee, day, ordered_events)
                result[employee][day] = shifts
                logger.info(
                    "employee_processed",
                    extra={"employee": employee, "day": str(day), "shifts": len(shifts)},
                )
        return result

    def _reconstruct_day(
        self,
        employee: str,
        day: date,
        ordered_events: List[AttendanceEvent],
    ) -> List[Shift]:
        if not ordered_events:
            return []

        # Ambiguous one-timestamp case: do not over-assume, mark for manual review.
        if len(ordered_events) == 1:
            ts = ordered_events[0].timestamp
            return [
                Shift(
                    employee_name=employee,
                    day=day,
                    shift_type=self._infer_shift_type(ts.time()),
                    check_in=ts,
                    check_out=None,
                    hours_worked=0.0,
                    issues=[ShiftIssue.AMBIGUOUS],
                )
            ]

        # Odd-length days are repaired with business assumptions only for the
        # morning slot; otherwise keep a highlighted ambiguous item.
        if len(ordered_events) % 2 == 1:
            first_event = ordered_events[0]
            if self._should_assume_missing_morning_checkout(first_event.timestamp.time()):
                assumed = AttendanceEvent(
                    employee_name=employee,
                    employee_id=first_event.employee_id,
                    day=day,
                    timestamp=datetime.combine(day, MISSING_CHECKOUT_ASSUMED_TIME),
                    sequence=ASSUMED_CHECKOUT_SEQUENCE,
                )
                ordered_events = [first_event, assumed, *ordered_events[1:]]
            elif self._should_assume_missing_morning_checkin(first_event.timestamp.time()):
                assumed = AttendanceEvent(
                    employee_name=employee,
                    employee_id=first_event.employee_id,
                    day=day,
                    timestamp=datetime.combine(day, MISSING_CHECKIN_ASSUMED_TIME),
                    sequence=ASSUMED_CHECKIN_SEQUENCE,
                )
                ordered_events = [assumed, *ordered_events]

        shifts: List[Shift] = []
        idx = 0
        while idx < len(ordered_events):
            check_in_event = ordered_events[idx]
            if idx + 1 >= len(ordered_events):
                shifts.append(
                    Shift(
                        employee_name=employee,
                        day=day,
                        shift_type=self._infer_shift_type(check_in_event.timestamp.time()),
                        check_in=check_in_event.timestamp,
                        check_out=None,
                        hours_worked=0.0,
                        issues=[ShiftIssue.AMBIGUOUS],
                    )
                )
                break

            check_out_event = ordered_events[idx + 1]
            shifts.append(self._build_shift(employee, check_in_event, check_out_event))
            idx += 2

        return shifts

    def _build_shift(
        self,
        employee: str,
        check_in_event: AttendanceEvent,
        check_out_event: AttendanceEvent,
    ) -> Shift:
        check_in = check_in_event.timestamp
        check_out = check_out_event.timestamp
        issues: List[ShiftIssue] = []
        assumed_check_in = check_in_event.sequence == ASSUMED_CHECKIN_SEQUENCE
        assumed_check_out = check_out_event.sequence == ASSUMED_CHECKOUT_SEQUENCE

        if assumed_check_in:
            issues.append(ShiftIssue.MISSING_CHECK_IN)
        if assumed_check_out:
            issues.append(ShiftIssue.MISSING_CHECK_OUT)

        # Legacy exports can keep both values on one day even when checkout is
        # after midnight. In that case, roll checkout to the next day.
        if check_out < check_in and check_out.time() < check_in.time():
            check_out = check_out + timedelta(days=1)

        if check_out <= check_in:
            issues.append(ShiftIssue.IMPOSSIBLE_SEQUENCE)
            logger.warning(
                "impossible_time_sequence",
                extra={
                    "employee": employee,
                    "check_in": check_in.isoformat(),
                    "check_out": check_out.isoformat(),
                },
            )
            return Shift(
                employee_name=employee,
                day=check_in_event.day,
                shift_type=self._infer_shift_type(check_in.time()),
                check_in=check_in,
                check_out=check_out,
                hours_worked=0.0,
                assumed_check_in=assumed_check_in,
                assumed_check_out=assumed_check_out,
                issues=issues,
            )

        return Shift(
            employee_name=employee,
            day=check_in_event.day,
            shift_type=self._infer_shift_type(check_in.time()),
            check_in=check_in,
            check_out=check_out,
            hours_worked=duration_hours(check_in, check_out),
            assumed_check_in=assumed_check_in,
            assumed_check_out=assumed_check_out,
            issues=issues,
        )

    @staticmethod
    def _should_assume_missing_morning_checkout(first_time: time) -> bool:
        return MORNING_START <= first_time < NOON_AMBIGUOUS_WINDOW_START

    @staticmethod
    def _should_assume_missing_morning_checkin(first_time: time) -> bool:
        return NOON_AMBIGUOUS_WINDOW_START <= first_time <= NOON_AMBIGUOUS_WINDOW_END

    @staticmethod
    def _infer_shift_type(t: time) -> ShiftType:
        if MORNING_START <= t < MORNING_END:
            return ShiftType.MORNING
        if AFTERNOON_START <= t < AFTERNOON_END:
            return ShiftType.AFTERNOON
        if t >= NIGHT_START:
            return ShiftType.NIGHT
        return ShiftType.EXTRA

