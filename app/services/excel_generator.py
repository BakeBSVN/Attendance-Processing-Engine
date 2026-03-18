from __future__ import annotations

import logging
import os
import re
from calendar import monthrange
from datetime import date
from typing import Dict, List

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

from app.models.shift import EmployeeSummary, ShiftIssue

logger = logging.getLogger(__name__)

YELLOW_FILL = PatternFill(start_color="FFFF00", end_color="FFFF00", fill_type="solid")
ORANGE_FILL = PatternFill(start_color="FFA500", end_color="FFA500", fill_type="solid")
RED_FILL = PatternFill(start_color="FF9999", end_color="FF9999", fill_type="solid")


class ExcelGenerator:
    """
    Generate the payroll Excel report from calculated summaries.
    """

    def generate_report(
        self,
        summaries: List[EmployeeSummary],
        output_dir: str,
        month: int,
    ) -> str:
        wb = Workbook()

        report_year = self._resolve_report_year(summaries)
        summary_headers = [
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
        thin_border = Border(
            left=Side(style="thin"),
            right=Side(style="thin"),
            top=Side(style="thin"),
            bottom=Side(style="thin"),
        )

        # Summary sheet aligned to the manual workbook format.
        summary_ws = wb.active
        summary_ws.title = "Tong hop"

        last_day = monthrange(report_year, month)[1]
        summary_ws.cell(
            row=1,
            column=1,
            value=(
                f"BẢNG TỔNG HỢP TIỀN LƯƠNG TỪ NGY 01.{month:02d}.{report_year} "
                f"ĐẾN HẾT NGY {last_day:02d}.{month:02d}.{report_year}"
            ),
        )
        summary_ws.append(summary_headers)

        for col_idx, width in enumerate(
            [6.44, 26.11, 14.66, 11.0, 13.0, 13.0, 11.89, 14.0, 12.89, 13.55, 13.0, 12.0],
            start=1,
        ):
            summary_ws.column_dimensions[chr(ord("A") + col_idx - 1)].width = width

        for cell in summary_ws[1]:
            cell.font = Font(name="Times New Roman", size=13, bold=True)
            cell.alignment = Alignment(vertical="center")
            cell.border = Border(bottom=Side(style="thin"))

        for cell in summary_ws[2]:
            cell.font = Font(name="Times New Roman", size=13, bold=True)
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            cell.border = thin_border

        # Build detail sheets first so summary rows can reference detail formulas.
        detail_ref_by_employee: Dict[str, Dict[str, str]] = {}
        used_sheet_names: set[str] = set()
        for summary in summaries:
            sheet_title = self._next_sheet_title(summary.employee_name, used_sheet_names)
            used_sheet_names.add(sheet_title)
            detail_ref_by_employee[summary.employee_name] = self._build_employee_sheet(
                wb=wb,
                sheet_title=sheet_title,
                summary=summary,
                thin_border=thin_border,
            )

        for idx, summary in enumerate(summaries, start=1):
            refs = detail_ref_by_employee.get(summary.employee_name, {})
            row_idx = summary_ws.max_row + 1
            summary_ws.append(
                [
                    idx,
                    summary.employee_name,
                    f"={refs.get('salary_total', '0')}",
                    0,
                    f"={refs.get('morning_allowance_total', '0')}",
                    f"={refs.get('two_shift_allowance_total', '0')}",
                    f"={refs.get('penalty_total', '0')}",
                    f"=C{row_idx}+D{row_idx}+E{row_idx}+F{row_idx}-G{row_idx}",
                    summary.advance,
                    f"=H{row_idx}-I{row_idx}",
                    0,
                    f"=J{row_idx}-K{row_idx}",
                ]
            )

        for row_idx in range(3, summary_ws.max_row + 1):
            for col_idx in range(1, len(summary_headers) + 1):
                cell = summary_ws.cell(row=row_idx, column=col_idx)
                cell.font = Font(name="Times New Roman", size=13, bold=False)
                cell.border = thin_border
            summary_ws.cell(row=row_idx, column=1).alignment = Alignment(horizontal="center")

        total_row = summary_ws.max_row + 1
        if summaries:
            for column in [3, 5, 6, 7, 8, 9, 10]:
                col_letter = chr(ord("A") + column - 1)
                summary_ws.cell(
                    row=total_row,
                    column=column,
                    value=f"=SUM({col_letter}3:{col_letter}{total_row - 1})",
                )
                summary_ws.cell(row=total_row, column=column).font = Font(
                    name="Times New Roman", size=13
                )

        os.makedirs(output_dir, exist_ok=True)
        output_path = os.path.join(output_dir, f"Luong Thang {month:02d}.xlsx")
        wb.save(output_path)
        logger.info("excel_report_saved", extra={"path": output_path})
        return output_path

    @staticmethod
    def _resolve_report_year(summaries: List[EmployeeSummary]) -> int:
        for summary in summaries:
            if summary.days:
                return summary.days[0].day.year
        return date.today().year

    def _build_employee_sheet(
        self,
        wb: Workbook,
        sheet_title: str,
        summary: EmployeeSummary,
        thin_border: Border,
    ) -> Dict[str, str]:
        ws = wb.create_sheet(title=sheet_title)
        ws.append([f"Chi tiết lương - {summary.employee_name}"])
        ws.append(
            [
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
        )
        ws.column_dimensions["A"].width = 12
        ws.column_dimensions["B"].width = 12
        ws.column_dimensions["C"].width = 10
        ws.column_dimensions["D"].width = 10
        ws.column_dimensions["E"].width = 10
        ws.column_dimensions["F"].width = 16
        ws.column_dimensions["G"].width = 14
        ws.column_dimensions["H"].width = 10
        ws.column_dimensions["I"].width = 10
        ws.column_dimensions["J"].width = 24

        ws["A1"].font = Font(name="Times New Roman", size=13, bold=True)
        ws["A1"].alignment = Alignment(vertical="center")
        for cell in ws[2]:
            cell.font = Font(name="Times New Roman", size=12, bold=True)
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            cell.border = thin_border

        row_idx = 3
        for day_summary in summary.days:
            for shift_idx, shift in enumerate(day_summary.shifts):
                note_parts: List[str] = []
                fill = None
                if ShiftIssue.MISSING_CHECK_IN in shift.issues:
                    note_parts.append("Thiếu vào")
                    fill = YELLOW_FILL
                if ShiftIssue.MISSING_CHECK_OUT in shift.issues:
                    note_parts.append("Thiếu ra")
                    fill = YELLOW_FILL
                if ShiftIssue.AMBIGUOUS in shift.issues:
                    note_parts.append("Mơ hồ")
                    fill = ORANGE_FILL
                if ShiftIssue.IMPOSSIBLE_SEQUENCE in shift.issues:
                    note_parts.append("Chuỗi thời gian không hợp lệ")
                    fill = RED_FILL

                allowance_value = day_summary.allowance if shift_idx == 0 else 0
                penalty_value = day_summary.penalty if shift_idx == 0 else 0

                ws.append(
                    [
                        day_summary.day,
                        shift.shift_type.name,
                        shift.check_in.time() if shift.check_in else "",
                        shift.check_out.time() if shift.check_out else "",
                        shift.hours_worked,
                        summary.hourly_rate,
                        f"=E{row_idx}*F{row_idx}",
                        allowance_value,
                        penalty_value,
                        ", ".join(note_parts),
                    ]
                )

                for col_idx in range(1, 11):
                    ws.cell(row=row_idx, column=col_idx).font = Font(
                        name="Times New Roman", size=12
                    )
                    ws.cell(row=row_idx, column=col_idx).border = thin_border

                if fill is not None:
                    for cell in ws[row_idx]:
                        cell.fill = fill

                row_idx += 1

        first_data_row = 3
        last_data_row = max(row_idx - 1, first_data_row)

        ws.append([])
        salary_total_row = ws.max_row + 1
        ws[f"A{salary_total_row}"] = "Tổng lương"
        ws[f"B{salary_total_row}"] = f"=SUM(G{first_data_row}:G{last_data_row})"

        morning_allowance_row = salary_total_row + 1
        ws[f"A{morning_allowance_row}"] = "Phụ cấp ca sng"
        ws[f"B{morning_allowance_row}"] = 0

        two_shift_allowance_row = morning_allowance_row + 1
        ws[f"A{two_shift_allowance_row}"] = "Phụ cấp 2 ca"
        ws[f"B{two_shift_allowance_row}"] = f"=SUM(H{first_data_row}:H{last_data_row})"

        penalty_total_row = two_shift_allowance_row + 1
        ws[f"A{penalty_total_row}"] = "Đi trể"
        ws[f"B{penalty_total_row}"] = f"=SUM(I{first_data_row}:I{last_data_row})"

        net_row = penalty_total_row + 1
        ws[f"A{net_row}"] = "Thực nhận"
        ws[f"B{net_row}"] = (
            f"=B{salary_total_row}+B{morning_allowance_row}+B{two_shift_allowance_row}-B{penalty_total_row}"
        )

        for total_row in [
            salary_total_row,
            morning_allowance_row,
            two_shift_allowance_row,
            penalty_total_row,
            net_row,
        ]:
            ws[f"A{total_row}"].font = Font(name="Times New Roman", size=12, bold=True)
            ws[f"B{total_row}"].font = Font(name="Times New Roman", size=12, bold=True)

        return {
            "salary_total": f"'{sheet_title}'!B{salary_total_row}",
            "morning_allowance_total": f"'{sheet_title}'!B{morning_allowance_row}",
            "two_shift_allowance_total": f"'{sheet_title}'!B{two_shift_allowance_row}",
            "penalty_total": f"'{sheet_title}'!B{penalty_total_row}",
        }

    def _next_sheet_title(self, employee_name: str, used_titles: set[str]) -> str:
        base = employee_name.strip() or "Employee"
        base = re.sub(r"[\\/*?:\[\]]", " ", base).strip()
        base = base[:31] or "Employee"
        if base not in used_titles:
            return base

        suffix = 2
        while True:
            suffix_text = f" ({suffix})"
            candidate = f"{base[:31 - len(suffix_text)]}{suffix_text}"
            if candidate not in used_titles:
                return candidate
            suffix += 1

