from __future__ import annotations

import logging
from pathlib import Path

import pandas as pd

logger = logging.getLogger(__name__)


def convert_xls_to_xlsx(file_path: str) -> str:
    """
    Convert legacy .xls files to .xlsx and return the normalized path.

    If the input path is not .xls, the same path is returned unchanged.
    """
    source_path = Path(file_path)
    suffix = source_path.suffix.lower()
    if suffix != ".xls":
        return str(source_path)

    if not source_path.exists():
        raise FileNotFoundError(f"Excel file not found: {source_path}")

    target_path = source_path.with_suffix(".xlsx")

    try:
        sheets = pd.read_excel(source_path, sheet_name=None, engine="xlrd")
        with pd.ExcelWriter(target_path, engine="openpyxl") as writer:
            for sheet_name, frame in sheets.items():
                normalized_name = str(sheet_name).strip() or "Sheet1"
                frame.to_excel(
                    writer,
                    sheet_name=normalized_name[:31],
                    index=False,
                )
    except Exception as exc:  # noqa: BLE001
        raise ValueError(
            f"Failed to convert .xls to .xlsx for {source_path}: {exc}"
        ) from exc

    logger.info(
        "xls_converted_to_xlsx",
        extra={"source_path": str(source_path), "target_path": str(target_path)},
    )
    return str(target_path)

