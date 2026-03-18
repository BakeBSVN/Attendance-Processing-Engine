from __future__ import annotations

import logging
import math
import os
import uuid
import json
import shutil
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Dict, List

from fastapi import UploadFile

from app.models.shift import AttendanceEvent, ShiftIssue
from app.services.excel_generator import ExcelGenerator
from app.services.excel_parser import EmployeeRecord, ExcelParser
from app.services.payroll_calculator import PayrollCalculator
from app.services.shift_engine import ShiftEngine
from app.utils.excel_converter import convert_xls_to_xlsx

logger = logging.getLogger(__name__)


@dataclass(slots=True)
class StoredAttendanceFile:
    file_id: str
    file_path: str
    original_filename: str
    employees: List[EmployeeRecord]


class PayrollValidationError(ValueError):
    def __init__(self, message: str, employees: List[str] | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.employees = employees or []


class PayrollService:
    """
    Orchestrates the end-to-end payroll processing flow.
    """

    _base_dir = Path(__file__).resolve().parents[2]
    _upload_dir = _base_dir / "uploads"
    _salary_store_path = _upload_dir / "employee_salaries.json"

    def __init__(self) -> None:
        self._parser = ExcelParser()
        self._shift_engine = ShiftEngine()
        self._calculator = PayrollCalculator()
        self._excel_generator = ExcelGenerator()

    async def process_upload(self, upload: UploadFile) -> Dict[str, object]:
        """
        Save an uploaded attendance Excel file to disk and register it.
        """
        self._upload_dir.mkdir(parents=True, exist_ok=True)
        file_id = str(uuid.uuid4())
        original_filename = upload.filename or "attendance.xlsx"
        suffix = Path(original_filename).suffix.lower() or ".xlsx"
        saved_path = self._upload_dir / f"{file_id}{suffix}"

        with saved_path.open("wb") as output_stream:
            shutil.copyfileobj(upload.file, output_stream)

        logger.info(
            "file_uploaded",
            extra={"original_name": original_filename},
        )
        logger.info("file_saved", extra={"file_path": str(saved_path)})
        logger.info("file_id_generated", extra={"file_id": file_id})

        normalized_path = convert_xls_to_xlsx(str(saved_path))
        if normalized_path != str(saved_path):
            logger.info(
                "attendance_file_converted",
                extra={"source_path": str(saved_path), "converted_path": normalized_path},
            )

        events, parsed_employees = self._parser.parse_attendance_with_employees(
            normalized_path
        )
        shifts_by_employee = self._shift_engine.reconstruct_shifts(events)

        employees_by_name: dict[str, EmployeeRecord] = {
            employee.employee_name: employee for employee in parsed_employees
        }
        for employee_name in sorted({event.employee_name for event in events}):
            employees_by_name.setdefault(
                employee_name,
                EmployeeRecord(employee_id=None, employee_name=employee_name),
            )

        employees = sorted(employees_by_name.keys())
        if not employees:
            raise PayrollValidationError("No employees found in uploaded file")

        saved_salary_index = self._load_salary_index()
        suggested_rates: Dict[str, float] = {}
        for employee in employees_by_name.values():
            rate = self._find_saved_hourly_rate(saved_salary_index, employee)
            if rate is not None:
                suggested_rates[employee.employee_name] = rate

        stored_file = StoredAttendanceFile(
            file_id=file_id,
            file_path=normalized_path,
            original_filename=original_filename,
            employees=sorted(
                employees_by_name.values(), key=lambda item: item.employee_name
            ),
        )
        self._save_file_metadata(stored_file)

        issues = self._collect_attendance_issues(shifts_by_employee)

        return {
            "file_id": file_id,
            "filename": original_filename,
            "employees_detected": employees,
            "hourly_rates": suggested_rates,
            "issues": issues,
        }

    async def generate_from_file_id(
        self,
        attendance_file_id: str,
        hourly_rates: Dict[str, float],
        holiday_multipliers: Dict[int, float] | None = None,
        advances: Dict[str, float] | None = None,
    ) -> str:
        """
        Generate a payroll report from a previously uploaded attendance file.
        """
        stored_file = self._load_file_metadata(attendance_file_id)
        if stored_file is None:
            candidate_path = self._upload_dir / f"{attendance_file_id}.xlsx"
            if not candidate_path.exists():
                raise FileNotFoundError(
                    f"Attendance file ID not found: {attendance_file_id}"
                )
            stored_file = StoredAttendanceFile(
                file_id=attendance_file_id,
                file_path=str(candidate_path),
                original_filename=candidate_path.name,
                employees=[],
            )

        logger.info(
            "file_loaded_for_payroll",
            extra={"file_id": attendance_file_id, "file_path": stored_file.file_path},
        )

        output_path = await self.generate_from_path(
            attendance_path=stored_file.file_path,
            hourly_rates=hourly_rates,
            expected_employees=[item.employee_name for item in stored_file.employees],
            holiday_multipliers=holiday_multipliers,
            advances=advances,
        )

        self._persist_hourly_rates(
            employees=stored_file.employees,
            hourly_rates=hourly_rates,
        )
        return output_path

    async def generate_from_path(
        self,
        attendance_path: str,
        hourly_rates: Dict[str, float],
        expected_employees: List[str] | None = None,
        holiday_multipliers: Dict[int, float] | None = None,
        advances: Dict[str, float] | None = None,
    ) -> str:
        """
        Generate a payroll report from an attendance file path.

        This keeps backward compatibility with path-based workflows and
        normalizes legacy .xls files before parsing.
        """
        normalized_path = convert_xls_to_xlsx(attendance_path)
        if normalized_path != attendance_path:
            logger.info(
                "attendance_file_converted",
                extra={
                    "source_path": attendance_path,
                    "converted_path": normalized_path,
                },
            )

        if not os.path.exists(normalized_path):
            raise FileNotFoundError(f"Attendance file not found: {normalized_path}")

        events: List[AttendanceEvent] = self._parser.parse_attendance(normalized_path)
        discovered_employees = sorted({event.employee_name for event in events})
        employees = expected_employees or discovered_employees

        if not employees:
            raise PayrollValidationError("No attendance rows found in uploaded file")

        self._validate_hourly_rates(
            employees=employees,
            hourly_rates=hourly_rates,
        )
        self._validate_advances(employees=employees, advances=advances or {})

        logger.info(
            "file_parsed",
            extra={
                "path": normalized_path,
                "events": len(events),
            },
        )

        shifts_by_employee = self._shift_engine.reconstruct_shifts(events)

        summaries = self._calculator.calculate(
            shifts_by_employee=shifts_by_employee,
            hourly_rates=hourly_rates,
            holiday_multipliers=holiday_multipliers,
            advances=advances,
        )

        output_path = self._excel_generator.generate_report(
            summaries=summaries,
            output_dir=os.path.dirname(normalized_path),
            month=date.today().month,
        )

        logger.info(
            "excel_generated",
            extra={
                "output_path": output_path,
            },
        )
        return output_path

    def _metadata_path(self, file_id: str) -> Path:
        return self._upload_dir / f"{file_id}.json"

    def _save_file_metadata(self, stored_file: StoredAttendanceFile) -> None:
        metadata = {
            "file_id": stored_file.file_id,
            "file_path": stored_file.file_path,
            "original_filename": stored_file.original_filename,
            "employees": [
                {
                    "employee_id": employee.employee_id,
                    "employee_name": employee.employee_name,
                }
                for employee in stored_file.employees
            ],
        }
        self._metadata_path(stored_file.file_id).write_text(
            json.dumps(metadata, ensure_ascii=False),
            encoding="utf-8",
        )

    def _load_file_metadata(self, file_id: str) -> StoredAttendanceFile | None:
        metadata_path = self._metadata_path(file_id)
        if not metadata_path.exists():
            return None

        payload = json.loads(metadata_path.read_text(encoding="utf-8"))
        raw_employees = payload.get("employees", [])
        employees: list[EmployeeRecord] = []
        for item in raw_employees:
            if isinstance(item, str):
                employees.append(EmployeeRecord(employee_id=None, employee_name=item))
                continue
            if isinstance(item, dict):
                name = str(item.get("employee_name", "")).strip()
                if not name:
                    continue
                raw_id = item.get("employee_id")
                employee_id = str(raw_id).strip() if raw_id is not None else None
                employees.append(
                    EmployeeRecord(employee_id=employee_id or None, employee_name=name)
                )

        return StoredAttendanceFile(
            file_id=str(payload["file_id"]),
            file_path=str(payload["file_path"]),
            original_filename=str(payload.get("original_filename", "attendance.xlsx")),
            employees=employees,
        )

    def _load_salary_index(self) -> dict[str, dict[str, object]]:
        if not self._salary_store_path.exists():
            return {}

        try:
            payload = json.loads(self._salary_store_path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            logger.warning("invalid_salary_store_payload")
            return {}

        if not isinstance(payload, list):
            return {}

        index: dict[str, dict[str, object]] = {}
        for item in payload:
            if not isinstance(item, dict):
                continue

            employee_name = str(item.get("employee_name", "")).strip()
            if not employee_name:
                continue

            employee_id_raw = item.get("employee_id")
            employee_id = (
                str(employee_id_raw).strip() if employee_id_raw is not None else None
            )

            hourly_rate = item.get("hourly_rate")
            if isinstance(hourly_rate, bool) or not isinstance(hourly_rate, (int, float)):
                continue

            key = employee_id or employee_name.lower()
            index[key] = {
                "employee_id": employee_id,
                "employee_name": employee_name,
                "hourly_rate": float(hourly_rate),
            }
        return index

    def _save_salary_index(self, index: dict[str, dict[str, object]]) -> None:
        self._upload_dir.mkdir(parents=True, exist_ok=True)
        unique_records: dict[tuple[str | None, str], dict[str, object]] = {}
        for item in index.values():
            employee_name = str(item["employee_name"]).strip()
            employee_id = item.get("employee_id")
            key = (str(employee_id).strip() if employee_id else None, employee_name)
            unique_records[key] = item

        payload = sorted(
            unique_records.values(),
            key=lambda item: str(item["employee_name"]),
        )
        self._salary_store_path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def _find_saved_hourly_rate(
        self,
        salary_index: dict[str, dict[str, object]],
        employee: EmployeeRecord,
    ) -> float | None:
        if employee.employee_id:
            by_id = salary_index.get(employee.employee_id)
            if by_id:
                return float(by_id["hourly_rate"])

        by_name = salary_index.get(employee.employee_name.lower())
        if by_name:
            return float(by_name["hourly_rate"])
        return None

    def _persist_hourly_rates(
        self,
        employees: List[EmployeeRecord],
        hourly_rates: Dict[str, float],
    ) -> None:
        if not employees:
            return

        salary_index = self._load_salary_index()
        for employee in employees:
            if employee.employee_name not in hourly_rates:
                continue

            rate = float(hourly_rates[employee.employee_name])
            item = {
                "employee_id": employee.employee_id,
                "employee_name": employee.employee_name,
                "hourly_rate": rate,
            }
            name_key = employee.employee_name.lower()
            salary_index[name_key] = item
            if employee.employee_id:
                salary_index[employee.employee_id] = item

        self._save_salary_index(salary_index)

    def _validate_hourly_rates(
        self,
        employees: List[str],
        hourly_rates: Dict[str, float],
    ) -> None:
        missing_employees = [emp for emp in employees if emp not in hourly_rates]
        if missing_employees:
            raise PayrollValidationError(
                f"Missing hourly rate for employees: {missing_employees}",
                employees=missing_employees,
            )

        invalid_employees = [
            emp
            for emp in employees
            if isinstance(hourly_rates.get(emp), bool)
            or not isinstance(hourly_rates.get(emp), (int, float))
            or not math.isfinite(float(hourly_rates[emp]))
            or float(hourly_rates[emp]) <= 0
        ]
        if invalid_employees:
            raise PayrollValidationError(
                f"Invalid hourly rate for employees: {invalid_employees}",
                employees=invalid_employees,
            )

    def _validate_advances(
        self,
        employees: List[str],
        advances: Dict[str, float],
    ) -> None:
        invalid_employees = [
            emp
            for emp in employees
            if emp in advances
            and (
                isinstance(advances.get(emp), bool)
                or not isinstance(advances.get(emp), (int, float))
                or not math.isfinite(float(advances[emp]))
                or float(advances[emp]) < 0
            )
        ]
        if invalid_employees:
            raise PayrollValidationError(
                f"Invalid advance for employees: {invalid_employees}",
                employees=invalid_employees,
            )

    def _collect_attendance_issues(
        self,
        shifts_by_employee,
    ) -> list[dict[str, str]]:
        issues: list[dict[str, str]] = []
        for employee, days in shifts_by_employee.items():
            for day, shifts in days.items():
                for shift in shifts:
                    for issue in shift.issues:
                        issues.append(
                            {
                                "employee": employee,
                                "date": day.isoformat(),
                                "issue": issue.name,
                                "note": self._issue_note(issue),
                            }
                        )
        return issues

    @staticmethod
    def _issue_note(issue: ShiftIssue) -> str:
        if issue is ShiftIssue.MISSING_CHECK_IN:
            return "Assumed check-in at 06:30"
        if issue is ShiftIssue.MISSING_CHECK_OUT:
            return "Assumed check-out at 12:00"
        if issue is ShiftIssue.AMBIGUOUS:
            return "Ambiguous timestamps, please review manually"
        if issue is ShiftIssue.IMPOSSIBLE_SEQUENCE:
            return "Invalid check-in/check-out order"
        return ""

