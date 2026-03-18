from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import date, datetime, time
import re
import unicodedata
from typing import List

import openpyxl

from app.models.shift import AttendanceEvent
from app.utils.time_utils import parse_time_cell

logger = logging.getLogger(__name__)


ATTENDANCE_SHEET_NAME = "Bảng ghi chấm công"
SHIFT_INFO_SHEET_NAME = "Thông tin xếp ca"

ATTENDANCE_SHEET_ALIASES = {
    "Bản ghi chấm công",
    "Bản ghi chấm cng",
    "Ban ghi cham cong",
    "Ban ghi cham cng",
}
SHIFT_INFO_SHEET_ALIASES = {
    "Bảng thng tin xếp ca",
    "Bang thong tin xep ca",
}


@dataclass(slots=True)
class AttendanceRowConfig:
    employee_column: str = "A"
    date_column: str = "B"
    time_column: str = "C"


@dataclass(slots=True)
class EmployeeRecord:
    employee_id: str | None
    employee_name: str


class ExcelParser:
    """
    Parse the attendance Excel file into structured events.
    """

    def __init__(self, row_config: AttendanceRowConfig | None = None) -> None:
        self._row_config = row_config or AttendanceRowConfig()

    def parse_attendance(self, path: str) -> List[AttendanceEvent]:
        events, _employees = self.parse_attendance_with_employees(path)
        return events

    def parse_attendance_with_employees(
        self,
        path: str,
    ) -> tuple[List[AttendanceEvent], List[EmployeeRecord]]:
        try:
            wb = openpyxl.load_workbook(path, data_only=True)
        except Exception as exc:  # noqa: BLE001
            raise ValueError(f"Failed to open Excel file: {exc}") from exc

        attendance_sheet_name = self._find_attendance_sheet_name(wb.sheetnames)
        if attendance_sheet_name is None:
            raise ValueError(
                f'Required sheet "{ATTENDANCE_SHEET_NAME}" not found in workbook'
            )

        shift_info_sheet_name = self._find_shift_info_sheet_name(wb.sheetnames)
        if shift_info_sheet_name is None:
            raise ValueError(
                f'Required sheet "{SHIFT_INFO_SHEET_NAME}" not found in workbook'
            )

        shift_ws = wb[shift_info_sheet_name]
        employee_map = self._parse_employee_map(shift_ws)
        employee_records = [
            EmployeeRecord(employee_id=employee_id, employee_name=name)
            for employee_id, name in sorted(employee_map.items(), key=lambda item: item[0])
        ]
        if not employee_map:
            logger.warning("empty_employee_map")

        attendance_ws = wb[attendance_sheet_name]
        events = self._parse_structured_attendance(attendance_ws, employee_map)
        if events:
            return events, employee_records

        # Fallback for simpler row-oriented templates that still use the same
        # attendance sheet name.
        fallback_events = self._parse_simple_attendance(attendance_ws)
        if not employee_records:
            employee_records = [
                EmployeeRecord(employee_id=None, employee_name=name)
                for name in sorted({event.employee_name for event in fallback_events})
            ]
        return fallback_events, employee_records

    def _parse_employee_map(self, ws) -> dict[str, str]:
        employee_map: dict[str, str] = {}

        id_col_idx = 0
        name_col_idx = 1
        for row_idx in range(1, min(ws.max_row, 5) + 1):
            row_values = [ws.cell(row=row_idx, column=col).value for col in range(1, ws.max_column + 1)]
            for idx, raw_value in enumerate(row_values):
                normalized = self._normalize_name(str(raw_value or ""))
                if normalized in {"m", "manhanvien", "nhanvien", "employeeid"}:
                    id_col_idx = idx
                if normalized in {"hoten", "tennhanvien", "employee", "employeename"}:
                    name_col_idx = idx

        for row in ws.iter_rows(min_row=1):
            employee_id = self._normalize_employee_id(
                row[id_col_idx].value if len(row) > id_col_idx else None
            )
            if employee_id is None:
                continue

            name_value = row[name_col_idx].value if len(row) > name_col_idx else None
            if not name_value or not str(name_value).strip():
                logger.warning(
                    "missing_employee_name",
                    extra={"employee_id": employee_id, "row": row[0].row},
                )
                continue

            employee_name = str(name_value).strip()
            employee_map.setdefault(employee_id, employee_name)

        return employee_map

    def _parse_structured_attendance(self, ws, employee_map: dict[str, str]) -> List[AttendanceEvent]:
        events: List[AttendanceEvent] = []
        month, year = self._extract_month_year(ws)
        sequence = 0

        row_idx = 1
        while row_idx <= ws.max_row:
            marker = ws.cell(row=row_idx, column=1).value
            normalized_marker = self._normalize_name(
                str(marker) if marker is not None else ""
            )
            if not normalized_marker.startswith("m"):
                row_idx += 1
                continue

            employee_id = self._normalize_employee_id(ws.cell(row=row_idx, column=3).value)
            if employee_id is None:
                logger.warning("missing_employee_id", extra={"row": row_idx})
                row_idx += 1
                continue

            employee_name = employee_map.get(employee_id)
            if employee_name is None:
                logger.warning(
                    "employee_id_not_mapped",
                    extra={"employee_id": employee_id, "row": row_idx},
                )
                row_idx += 4
                continue

            day_row_idx = row_idx + 1
            time_row_idx = row_idx + 3
            if time_row_idx > ws.max_row:
                break

            for col_idx in range(1, ws.max_column + 1):
                day_value = ws.cell(row=day_row_idx, column=col_idx).value
                day_num = self._coerce_day_number(day_value)
                if day_num is None:
                    continue

                cell_value = ws.cell(row=time_row_idx, column=col_idx).value
                for parsed_time in self._parse_time_values(cell_value):
                    try:
                        event_day = date(year, month, day_num)
                    except ValueError:
                        logger.warning(
                            "invalid_day_in_month",
                            extra={
                                "employee": employee_name,
                                "day": day_num,
                                "month": month,
                                "year": year,
                            },
                        )
                        continue

                    events.append(
                        AttendanceEvent(
                            employee_name=employee_name,
                            day=event_day,
                            timestamp=datetime.combine(event_day, parsed_time),
                            employee_id=employee_id,
                            sequence=sequence,
                        )
                    )
                    sequence += 1

            row_idx += 4

        return events

    def _parse_simple_attendance(self, ws) -> List[AttendanceEvent]:
        events: List[AttendanceEvent] = []
        sequence = 0
        for row in ws.iter_rows(min_row=2):  # skip header
            employee_cell = self._get_cell_by_column(
                row, self._row_config.employee_column
            )
            date_cell = self._get_cell_by_column(row, self._row_config.date_column)
            time_cell = self._get_cell_by_column(row, self._row_config.time_column)

            if employee_cell is None or date_cell is None or time_cell is None:
                logger.warning(
                    "malformed_row",
                    extra={"row": getattr(row[0], "row", None)},
                )
                continue

            employee_raw = employee_cell.value
            if not employee_raw or not str(employee_raw).strip():
                # Empty row, skip quietly.
                continue

            employee_name = str(employee_raw).strip()

            date_value = date_cell.value
            if isinstance(date_value, datetime):
                day = date_value.date()
            elif isinstance(date_value, str):
                try:
                    day = datetime.strptime(date_value.strip(), "%Y-%m-%d").date()
                except ValueError:
                    try:
                        day = datetime.strptime(date_value.strip(), "%d-%m-%Y").date()
                    except ValueError:
                        logger.warning(
                            "invalid_date_value",
                            extra={
                                "employee": employee_name,
                                "row": date_cell.row,
                                "value": date_value,
                            },
                        )
                        continue
            elif hasattr(date_value, "year") and hasattr(date_value, "month") and hasattr(date_value, "day"):
                day = datetime(date_value.year, date_value.month, date_value.day).date()
            else:
                logger.warning(
                    "missing_or_invalid_date",
                    extra={
                        "employee": employee_name,
                        "row": date_cell.row,
                        "value": str(date_value),
                    },
                )
                continue

            parsed_times = self._parse_time_values(time_cell.value)
            if not parsed_times:
                logger.warning(
                    "invalid_time_value",
                    extra={
                        "employee": employee_name,
                        "row": time_cell.row,
                        "value": str(time_cell.value),
                    },
                )
                continue

            for parsed_time in parsed_times:
                event = AttendanceEvent(
                    employee_name=employee_name,
                    day=day,
                    timestamp=datetime.combine(day, parsed_time),
                    sequence=sequence,
                )
                events.append(event)
                sequence += 1

        return events

    def _get_cell_by_column(self, row: tuple, column_letter: str):
        idx = ord(column_letter.upper()) - ord("A")
        if idx < 0 or idx >= len(row):
            return None
        return row[idx]

    def _find_attendance_sheet_name(self, sheet_names: List[str]) -> str | None:
        return self._find_sheet_name(
            sheet_names,
            target_name=ATTENDANCE_SHEET_NAME,
            aliases=ATTENDANCE_SHEET_ALIASES,
        )

    def _find_shift_info_sheet_name(self, sheet_names: List[str]) -> str | None:
        return self._find_sheet_name(
            sheet_names,
            target_name=SHIFT_INFO_SHEET_NAME,
            aliases=SHIFT_INFO_SHEET_ALIASES,
        )

    def _find_sheet_name(
        self,
        sheet_names: List[str],
        target_name: str,
        aliases: set[str],
    ) -> str | None:
        if target_name in sheet_names:
            return target_name

        normalized_target = self._normalize_name(target_name)
        normalized_aliases = {self._normalize_name(x) for x in aliases}
        for sheet_name in sheet_names:
            normalized_name = self._normalize_name(sheet_name)
            if normalized_name == normalized_target or normalized_name in normalized_aliases:
                return sheet_name
        return None

    def _extract_month_year(self, ws) -> tuple[int, int]:
        for row_idx in range(1, min(ws.max_row, 8) + 1):
            for col_idx in range(1, min(ws.max_column, 8) + 1):
                cell_value = ws.cell(row=row_idx, column=col_idx).value
                if not isinstance(cell_value, str):
                    continue
                match = re.search(r"(\d{2})-(\d{2})-(\d{4})", cell_value)
                if match:
                    _day, month, year = match.groups()
                    return int(month), int(year)

        today = datetime.today()
        return today.month, today.year

    def _coerce_day_number(self, value: object) -> int | None:
        if isinstance(value, bool):
            return None
        if isinstance(value, int):
            return value if 1 <= value <= 31 else None
        if isinstance(value, float) and value.is_integer():
            candidate = int(value)
            return candidate if 1 <= candidate <= 31 else None
        if isinstance(value, str):
            stripped = value.strip()
            if stripped.isdigit():
                candidate = int(stripped)
                return candidate if 1 <= candidate <= 31 else None
        return None

    def _normalize_employee_id(self, value: object) -> str | None:
        if value is None or isinstance(value, bool):
            return None
        if isinstance(value, int):
            return str(value)
        if isinstance(value, float) and value.is_integer():
            return str(int(value))
        if isinstance(value, str):
            stripped = value.strip()
            if not stripped:
                return None
            if self._normalize_name(stripped) in {
                "m",
                "manhanvien",
                "nhanvien",
                "employeeid",
            }:
                return None
            if re.fullmatch(r"[A-Za-z0-9_-]+", stripped):
                return stripped
            return None
        return None

    def _parse_time_values(self, value: object) -> List[time]:
        if value is None:
            return []

        if isinstance(value, datetime):
            return [value.time()]

        if isinstance(value, time):
            return [value]

        if isinstance(value, str):
            tokens = [segment.strip() for segment in re.split(r"[\n,;]+", value) if segment.strip()]
            times: List[time] = []
            for token in tokens:
                parsed = parse_time_cell(token)
                if parsed is None:
                    continue
                times.append(parsed.time())
            return times

        parsed = parse_time_cell(value)
        return [parsed.time()] if parsed is not None else []

    def _normalize_name(self, text: str) -> str:
        normalized = unicodedata.normalize("NFKD", text)
        without_marks = "".join(ch for ch in normalized if not unicodedata.combining(ch))
        return "".join(ch for ch in without_marks.lower() if ch.isalnum())

