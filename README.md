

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

## Luu y

- Frontend dang dung `http://localhost:8000` trong `frontend/lib/api.ts`.
- Backend validate thieu/sai `hourly_rates` va tra loi `400` ro rang.
- Frontend co goi `GET /api/payroll-history`, hien backend chua co endpoint nay.

## Test

```bash
pytest -q
```
