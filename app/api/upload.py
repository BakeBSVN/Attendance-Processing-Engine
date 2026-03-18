from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, File, HTTPException, UploadFile
from pydantic import BaseModel, Field

from app.services.payroll_service import PayrollService, PayrollValidationError

router = APIRouter(tags=["upload"])


class UploadAttendanceResponse(BaseModel):
    file_id: str
    filename: str
    employees_detected: list[str]
    hourly_rates: dict[str, float] = Field(default_factory=dict)
    issues: list[dict[str, str]] = Field(default_factory=list)


@router.post("/upload-attendance")
async def upload_attendance_file(
    file: Annotated[
        UploadFile,
        File(
            ...,
            description="Attendance file (.xls or .xlsx)",
            media_type="multipart/form-data",
        ),
    ],
) -> UploadAttendanceResponse:
    """
    Upload an attendance Excel file.

    The file is parsed and a generated attendance_file_id is returned.
    """
    if not file.filename:
        raise HTTPException(status_code=400, detail="Missing filename")

    suffix = file.filename.lower().rsplit(".", 1)[-1] if "." in file.filename else ""
    if suffix not in {"xls", "xlsx"}:
        raise HTTPException(
            status_code=400,
            detail={"message": "Only .xls and .xlsx files are supported"},
        )

    service = PayrollService()
    try:
        result = await service.process_upload(file)
    except PayrollValidationError as exc:
        raise HTTPException(
            status_code=400,
            detail={"message": exc.message, "employees": exc.employees},
        ) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail={"message": str(exc)}) from exc

    return UploadAttendanceResponse(**result)

