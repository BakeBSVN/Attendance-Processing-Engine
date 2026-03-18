from __future__ import annotations

import logging
import math
from datetime import date, datetime, timedelta
from typing import Dict, Iterable, List

from app.models.shift import (
    MORNING_START,
    DaySummary,
    EmployeeSummary,
    Shift,
    ShiftType,
)

logger = logging.getLogger(__name__)

LATE_TOLERANCE_MINUTES = 10
LATE_PENALTY_MAX_CHECKIN = timedelta(hours=7, minutes=30)
LATE_PENALTY_PER_MINUTE = 1000
CONTINUOUS_SHIFT_ALLOWANCE = 20_000
THREE_SHIFT_ALLOWANCE = 40_000
NIGHT_TO_MORNING_ALLOWANCE = 20_000


class PayrollCalculator:
    """
    Compute salary, penalties, and allowances from reconstructed shifts.
    """

    def calculate(
        self,
        shifts_by_employee: Dict[str, Dict[date, List[Shift]]],
        hourly_rates: Dict[str, float],
        holiday_multipliers: Dict[int, float] | None = None,
        advances: Dict[str, float] | None = None,
    ) -> List[EmployeeSummary]:
        summaries: List[EmployeeSummary] = []
        validated_multipliers = self._normalize_holiday_multipliers(
            holiday_multipliers or {}
        )
        advances_map = advances or {}

        for employee, days in shifts_by_employee.items():
            days_sorted = sorted(days.items(), key=lambda x: x[0])
            day_summaries: List[DaySummary] = []
            total_hours = 0.0
            total_salary = 0.0
            total_allowance = 0
            total_penalty = 0
            had_night_previous_day = False

            employee_rate = hourly_rates.get(employee)
            if employee_rate is None:
                raise ValueError(f"Missing hourly rate for {employee}")
            if not math.isfinite(employee_rate) or employee_rate <= 0:
                raise ValueError(f"Invalid hourly rate for {employee}")

            for day, shifts in days_sorted:
                day_hours = sum(s.hours_worked for s in shifts)
                penalty = self._compute_penalty(shifts)
                allowance = self._compute_allowance(
                    day=day,
                    shifts=shifts,
                    had_night_previous_day=had_night_previous_day,
                )
                multiplier = validated_multipliers.get(day.day, 1.0)
                salary = day_hours * employee_rate * multiplier

                total_hours += day_hours
                total_salary += salary
                total_allowance += allowance
                total_penalty += penalty

                had_night_previous_day = any(
                    shift.shift_type is ShiftType.NIGHT for shift in shifts
                )

                day_summaries.append(
                    DaySummary(
                        employee_name=employee,
                        day=day,
                        shifts=shifts,
                        total_hours=day_hours,
                        salary=salary,
                        allowance=allowance,
                        penalty=penalty,
                    )
                )

            advance = float(advances_map.get(employee, 0) or 0)
            if not math.isfinite(advance) or advance < 0:
                raise ValueError(f"Invalid advance for {employee}")

            summaries.append(
                EmployeeSummary(
                    employee_name=employee,
                    hourly_rate=employee_rate,
                    days=day_summaries,
                    total_hours=total_hours,
                    total_salary=total_salary,
                    total_allowance=total_allowance,
                    total_penalty=total_penalty,
                    advance=int(round(advance)),
                )
            )
        return summaries

    def _compute_penalty(self, shifts: Iterable[Shift]) -> int:
        """Compute late penalties for morning shifts."""
        penalty = 0
        for shift in shifts:
            if shift.shift_type is not ShiftType.MORNING:
                continue
            if not shift.check_in:
                continue
            if shift.assumed_check_in:
                # Missing check-in fallback is not punishable.
                continue
            scheduled_start = datetime.combine(shift.day, MORNING_START)
            tolerance = scheduled_start + timedelta(minutes=LATE_TOLERANCE_MINUTES)
            latest_penalty_checkin = scheduled_start + LATE_PENALTY_MAX_CHECKIN
            if shift.check_in <= tolerance:
                continue
            if shift.check_in > latest_penalty_checkin:
                continue
            minutes_late = int(
                (shift.check_in - tolerance).total_seconds() // 60
            )
            if minutes_late > 0:
                amount = minutes_late * LATE_PENALTY_PER_MINUTE
                penalty += amount
                logger.info(
                    "late_penalty_applied",
                    extra={
                        "employee": shift.employee_name,
                        "day": str(shift.day),
                        "minutes_late": minutes_late,
                        "amount": amount,
                    },
                )
        return penalty

    def _compute_allowance(
        self,
        day: date,
        shifts: List[Shift],
        had_night_previous_day: bool,
    ) -> int:
        """
        Compute allowances for two-shift, three-shift, and night-to-morning rules.
        """
        allowance = 0

        shift_types = {shift.shift_type for shift in shifts}
        has_morning = ShiftType.MORNING in shift_types
        has_afternoon = ShiftType.AFTERNOON in shift_types
        has_night = ShiftType.NIGHT in shift_types

        if has_morning and has_afternoon and has_night:
            allowance += THREE_SHIFT_ALLOWANCE
        elif (has_morning and has_afternoon) or (has_afternoon and has_night):
            allowance += CONTINUOUS_SHIFT_ALLOWANCE

        if had_night_previous_day:
            morning_shift = next(
                (s for s in shifts if s.shift_type is ShiftType.MORNING and s.check_in),
                None,
            )
            morning_cutoff = (
                datetime.combine(day, MORNING_START) + timedelta(minutes=5)
            ).time()
            if (
                morning_shift
                and morning_shift.check_in
                and morning_shift.check_in.time() <= morning_cutoff
            ):
                allowance += NIGHT_TO_MORNING_ALLOWANCE

        return allowance

    def _normalize_holiday_multipliers(
        self,
        holiday_multipliers: Dict[int, float],
    ) -> Dict[int, float]:
        normalized: Dict[int, float] = {}
        for raw_day, raw_multiplier in holiday_multipliers.items():
            day = int(raw_day)
            multiplier = float(raw_multiplier)
            if day < 1 or day > 31:
                raise ValueError(f"Invalid holiday day: {day}")
            if not math.isfinite(multiplier) or multiplier <= 0:
                raise ValueError(f"Invalid holiday multiplier for day {day}")
            normalized[day] = multiplier
        return normalized

