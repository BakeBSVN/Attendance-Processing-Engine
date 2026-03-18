from __future__ import annotations

import asyncio
from datetime import date, datetime
from io import BytesIO
from pathlib import Path

import pytest
from fastapi import UploadFile

from app.models.shift import AttendanceEvent

from app.services.excel_parser import EmployeeRecord
from app.services.payroll_service import PayrollService, PayrollValidationError


def test_validate_hourly_rates_raises_for_missing_employee_rate() -> None:
    service = PayrollService()

    with pytest.raises(PayrollValidationError) as exc_info:
        service._validate_hourly_rates(
            employees=["Nguyen Van A", "Tran Van B"],
            hourly_rates={"Nguyen Van A": 23_000},
        )

    assert exc_info.value.employees == ["Tran Van B"]


def test_validate_hourly_rates_raises_for_non_positive_rate() -> None:
    service = PayrollService()

    with pytest.raises(PayrollValidationError) as exc_info:
        service._validate_hourly_rates(
            employees=["Le Van C"],
            hourly_rates={"Le Van C": -1},
        )

    assert exc_info.value.employees == ["Le Van C"]


def test_validate_hourly_rates_accepts_valid_map() -> None:
    service = PayrollService()

    service._validate_hourly_rates(
        employees=["Pham Van D"],
        hourly_rates={"Pham Van D": 18_000},
    )


def test_generate_from_file_id_loads_file_from_disk(tmp_path, monkeypatch) -> None:
    service = PayrollService()
    monkeypatch.setattr(PayrollService, "_upload_dir", tmp_path)

    upload = UploadFile(filename="attendance.xlsx", file=BytesIO(b"dummy"))

    monkeypatch.setattr(
        "app.services.payroll_service.convert_xls_to_xlsx",
        lambda path: path,
    )
    monkeypatch.setattr(
        service._parser,
        "parse_attendance_with_employees",
        lambda _path: (
            [
                AttendanceEvent(
                    employee_name="EMP001",
                    day=date(2026, 1, 2),
                    timestamp=datetime(2026, 1, 2, 6, 0),
                )
            ],
            [],
        ),
    )
    monkeypatch.setattr(
        service._shift_engine,
        "reconstruct_shifts",
        lambda _events: {"EMP001": {}},
    )
    monkeypatch.setattr(service._calculator, "calculate", lambda **_kwargs: [])
    monkeypatch.setattr(
        service._excel_generator,
        "generate_report",
        lambda **_kwargs: str(tmp_path / "Luong Thang 01.xlsx"),
    )

    upload_result = asyncio.run(service.process_upload(upload))
    assert Path(tmp_path / f"{upload_result['file_id']}.json").exists()

    output_path = asyncio.run(
        service.generate_from_file_id(
            attendance_file_id=str(upload_result["file_id"]),
            hourly_rates={"EMP001": 23_000},
        )
    )

    assert output_path.endswith("Luong Thang 01.xlsx")


def test_process_upload_returns_full_employee_list_from_shift_info(
    tmp_path,
    monkeypatch,
) -> None:
    service = PayrollService()
    monkeypatch.setattr(PayrollService, "_upload_dir", tmp_path)

    upload = UploadFile(filename="attendance.xlsx", file=BytesIO(b"dummy"))

    monkeypatch.setattr(
        "app.services.payroll_service.convert_xls_to_xlsx",
        lambda path: path,
    )
    monkeypatch.setattr(
        service._parser,
        "parse_attendance_with_employees",
        lambda _path: (
            [
                AttendanceEvent(
                    employee_name="EMP001",
                    day=date(2026, 1, 2),
                    timestamp=datetime(2026, 1, 2, 6, 0),
                )
            ],
            [
                EmployeeRecord(employee_id="1", employee_name="EMP001"),
                EmployeeRecord(employee_id="2", employee_name="EMP002"),
                EmployeeRecord(employee_id="3", employee_name="EMP003"),
            ],
        ),
    )

    result = asyncio.run(service.process_upload(upload))

    assert result["employees_detected"] == ["EMP001", "EMP002", "EMP003"]


