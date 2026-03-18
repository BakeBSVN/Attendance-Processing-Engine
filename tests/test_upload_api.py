from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app
from app.services.payroll_service import PayrollService


def test_upload_attendance_accepts_multipart_file(monkeypatch) -> None:
    async def fake_process_upload(self, _upload):
        return {
            "file_id": "abc123",
            "filename": "attendance.xlsx",
            "employees_detected": ["Nguyen Van A"],
        }

    monkeypatch.setattr(PayrollService, "process_upload", fake_process_upload)

    client = TestClient(app)
    response = client.post(
        "/api/upload-attendance",
        files={
            "file": (
                "attendance.xlsx",
                b"dummy",
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
        },
    )

    assert response.status_code == 200
    assert response.json()["file_id"] == "abc123"


def test_upload_attendance_rejects_unsupported_extension() -> None:
    client = TestClient(app)
    response = client.post(
        "/api/upload-attendance",
        files={"file": ("attendance.csv", b"dummy", "text/csv")},
    )

    assert response.status_code == 400
    assert response.json()["detail"]["message"] == "Only .xls and .xlsx files are supported"

