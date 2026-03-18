from __future__ import annotations

from pathlib import Path
from urllib.parse import quote

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from app.services.payroll_service import PayrollService, PayrollValidationError

router = APIRouter(tags=["payroll"])
download_router = APIRouter(tags=["download"])


class GeneratePayrollRequest(BaseModel):
    attendance_file_id: str
    hourly_rates: dict[str, float] = Field(default_factory=dict)
    holiday_multipliers: dict[int, float] = Field(default_factory=dict)
    advances: dict[str, float] = Field(default_factory=dict)


class GeneratePayrollResponse(BaseModel):
    filename: str
    download_url: str


@router.post("/generate-payroll")
async def generate_payroll(
    request: Request,
    payload: GeneratePayrollRequest,
) -> GeneratePayrollResponse:
    """
    Generate a payroll report from a previously uploaded attendance file.
    """
    attendance_file_id = payload.attendance_file_id.strip()
    if not attendance_file_id or attendance_file_id == "string":
        raise HTTPException(
            status_code=400,
            detail={"message": "Invalid attendance_file_id. Upload attendance first."},
        )

    service = PayrollService()
    try:
        output_path = await service.generate_from_file_id(
            attendance_file_id=attendance_file_id,
            hourly_rates=payload.hourly_rates,
            holiday_multipliers=payload.holiday_multipliers,
            advances=payload.advances,
        )
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except PayrollValidationError as exc:
        raise HTTPException(
            status_code=400,
            detail={"message": exc.message, "employees": exc.employees},
        ) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail={"message": str(exc)}) from exc

    filename = Path(output_path).name
    base_url = str(request.base_url).rstrip("/")
    encoded_filename = quote(filename, safe="")

    return GeneratePayrollResponse(
        filename=filename,
        download_url=f"{base_url}/download/{encoded_filename}",
    )


@download_router.get("/download/{filename}")
def download_file(filename: str) -> FileResponse:
    """
    Download a generated payroll file from the uploads directory.
    """
    if Path(filename).name != filename:
        raise HTTPException(status_code=400, detail="Invalid filename")

    file_path = PayrollService._upload_dir / filename
    if not file_path.exists() or not file_path.is_file():
        raise HTTPException(status_code=404, detail=f"File not found: {filename}")

    return FileResponse(path=str(file_path), filename=filename)

