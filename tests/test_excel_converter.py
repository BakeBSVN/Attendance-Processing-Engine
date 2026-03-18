from __future__ import annotations

import pandas as pd
import pytest

from app.utils.excel_converter import convert_xls_to_xlsx


def test_convert_xls_to_xlsx_passthrough_for_xlsx(tmp_path) -> None:
    source = tmp_path / "attendance.xlsx"
    source.write_bytes(b"placeholder")

    result = convert_xls_to_xlsx(str(source))

    assert result == str(source)


def test_convert_xls_to_xlsx_converts_legacy_file(tmp_path, monkeypatch) -> None:
    source = tmp_path / "attendance.xls"
    source.write_bytes(b"legacy")

    def fake_read_excel(*_args, **_kwargs):
        return {
            "Bang ghi cham cong": pd.DataFrame(
                {
                    "employee": ["Alice"],
                    "date": ["2026-03-15"],
                    "time": ["06:00"],
                }
            )
        }

    monkeypatch.setattr(pd, "read_excel", fake_read_excel)

    result = convert_xls_to_xlsx(str(source))

    assert result.endswith(".xlsx")
    assert (tmp_path / "attendance.xlsx").exists()


def test_convert_xls_to_xlsx_missing_file_raises() -> None:
    with pytest.raises(FileNotFoundError):
        convert_xls_to_xlsx("/tmp/not-found-attendance.xls")

