from __future__ import annotations

from openpyxl import Workbook

from app.services.excel_parser import ExcelParser


def test_parser_reads_structured_attendance_with_employee_mapping(tmp_path) -> None:
    wb = Workbook()
    shift_ws = wb.active
    shift_ws.title = "Thông tin xếp ca"
    shift_ws.append(["M", "Họ và tên"])
    shift_ws.append([1, "Nguyen Van A"])

    attendance_ws = wb.create_sheet("Bảng ghi chấm công")
    attendance_ws.append(["header"])
    attendance_ws.append(["Ngy thng:", None, "01-01-2026 ~ 31-01-2026"])
    attendance_ws.append(["M", None, 1])
    attendance_ws.append([1, 2, 3])
    attendance_ws.append(["Thu", "Fri", "Sat"])
    attendance_ws.append(["06:00\n12:00", None, "13:00"])

    path = tmp_path / "attendance.xlsx"
    wb.save(path)

    events = ExcelParser().parse_attendance(str(path))

    assert len(events) == 3
    assert events[0].employee_name == "Nguyen Van A"


def test_parser_skips_invalid_rows_without_crashing(tmp_path) -> None:
    wb = Workbook()
    shift_ws = wb.active
    shift_ws.title = "Bảng thng tin xếp ca"
    shift_ws.append(["M", "Họ và tên"])
    shift_ws.append([1, "Nguyen Van A"])

    attendance_ws = wb.create_sheet("Bản ghi chấm cng")
    attendance_ws.append(["header"])
    attendance_ws.append(["Ngy thng:", None, "01-01-2026 ~ 31-01-2026"])
    attendance_ws.append(["M", None, 1])
    attendance_ws.append([1, 2, 32])
    attendance_ws.append(["Thu", "Fri", "Sat"])
    attendance_ws.append([None, "invalid-time", "06:30"])

    path = tmp_path / "attendance.xlsx"
    wb.save(path)

    events = ExcelParser().parse_attendance(str(path))

    assert len(events) == 0

