

### Backend

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

- API docs: `http://localhost:8000/docs`

### Frontend

```bash
cd frontend
npm install
npm run dev
```

- Frontend: `http://localhost:3000`

### Docker

```bash
docker compose up --build
```

## Luong xu ly

1. Upload file attendance (`.xls` / `.xlsx`) qua `POST /api/upload-attendance`.
2. Nhan danh sach nhan vien, nhap `hourly_rates` theo tung nguoi.
3. Generate payroll qua `POST /api/generate-payroll`.
4. Download file qua `GET /download/{filename}`.

## Test

```bash
pytest -q
```
