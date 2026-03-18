from __future__ import annotations

from datetime import date, datetime

from openpyxl import load_workbook

from app.models.shift import DaySummary, EmployeeSummary, Shift, ShiftType
from app.services.excel_generator import ExcelGenerator


def _employee_summary() -> EmployeeSummary:
    day = date(2026, 1, 5)
    shift = Shift(
        employee_name="Alice",
        day=day,
        shift_type=ShiftType.MORNING,
        check_in=datetime(2026, 1, 5, 6, 0),
        check_out=datetime(2026, 1, 5, 12, 0),
        hours_worked=6.0,
    )
    day_summary = DaySummary(
        employee_name="Alice",
        day=day,
        shifts=[shift],
        total_hours=6.0,
        salary=138000.0,
        allowance=0,
        penalty=0,
    )
    return EmployeeSummary(
        employee_name="Alice",
        hourly_rate=23000.0,
        days=[day_summary],
        total_hours=6.0,
        total_salary=138000.0,
        total_allowance=0,
        total_penalty=0,
        advance=0,
    )


def test_excel_generator_matches_manual_summary_headers_and_styles(tmp_path) -> None:
    output_path = ExcelGenerator().generate_report(
        summaries=[_employee_summary()],
        output_dir=str(tmp_path),
        month=1,
    )

    wb = load_workbook(output_path)
    ws = wb["Tong hop"]

    assert ws["A1"].value == (
        "BẢNG TỔNG HỢP TIỀN LƯƠNG TỪ NGY 01.01.2026 ĐẾN HẾT NGY 31.01.2026"
    )

    expected_headers = [
        "TT",
        "Họ v Tn",
        "Tiền cng theo giờ",
        "Thưởng",
        "Phụ cấp ca sng",
        "Phụ cấp 2 ca",
        "Đi trể",
        "Thực nhận",
        "Ứng",
        "Cn lại",
        "Tnh nhầm",
        "Chnh lệch",
    ]
    actual_headers = [ws.cell(row=2, column=col).value for col in range(1, 13)]
    assert actual_headers == expected_headers

    assert ws["A2"].font.name == "Times New Roman"
    assert ws["A2"].font.bold is True
    assert ws["A2"].alignment.horizontal == "center"
    assert ws["A2"].border.left.style == "thin"
    assert ws["C3"].value == "='Alice'!B4"
    assert ws["E3"].value == "='Alice'!B5"
    assert ws["F3"].value == "='Alice'!B6"
    assert ws["G3"].value == "='Alice'!B7"
    assert ws["H3"].value == "=C3+D3+E3+F3-G3"
    assert ws["J3"].value == "=H3-I3"
    assert ws["L3"].value == "=J3-K3"


def test_excel_generator_detail_sheet_header_structure(tmp_path) -> None:
    output_path = ExcelGenerator().generate_report(
        summaries=[_employee_summary()],
        output_dir=str(tmp_path),
        month=1,
    )

    wb = load_workbook(output_path)
    ws = wb["Alice"]

    assert ws["A1"].value == "Chi tiết lương - Alice"
    expected_headers = [
        "Ngy",
        "Ca",
        "Giờ vo",
        "Giờ ra",
        "Giờ lm",
        "Tiền cng theo giờ",
        "Lương",
        "Phụ cấp",
        "Đi trể",
        "Ghi ch",
    ]
    actual_headers = [ws.cell(row=2, column=col).value for col in range(1, 11)]
    assert actual_headers == expected_headers
    assert ws["G3"].value == "=E3*F3"
    assert ws["B4"].value == "=SUM(G3:G3)"
    assert ws["B5"].value == 0
    assert ws["B6"].value == "=SUM(H3:H3)"
    assert ws["B7"].value == "=SUM(I3:I3)"
    assert ws["B8"].value == "=B4+B5+B6-B7"

