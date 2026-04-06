# 📦 POC Validator

> **Automated Proof-of-Collection validation for road freight operations.**  
> Upload an LR image → get a real-time Accept / Reject decision in under two seconds.

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue?logo=python)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi)](https://fastapi.tiangolo.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](CONTRIBUTING.md)

---

## Why POC Validator?

In road freight logistics, drivers capture a photo of the **Lorry Receipt (LR)** at the time of collection as proof. Today this process is largely manual:

- Operations teams receive hundreds of images per day.
- Blurry or unreadable photos slip through, causing disputes.
- OCR is done offline (if at all), delaying billing and reconciliation.
- Fake or duplicate dockets go undetected without automated DB lookup.

**POC Validator** closes this gap with a lightweight API that any driver app or TMS can call.

---

## How It Works

```
Driver uploads POC image
         │
         ▼
 [1] Content-type guard (JPEG / PNG / WEBP / BMP)
         │
         ▼
 [2] Image saved to disk
         │
         ▼
 [3] Blur Detection  ──── variance < 100? ──▶  ✗ Rejected: Blurry Image
         │
         ▼ clear image
 [4] OCR  (EasyOCR — runs on CPU, no GPU needed)
         │
         ▼
 [5] Docket Extraction  ─── no LR match? ────▶  ✗ Rejected: No Docket Found
         │
         ▼ docket extracted
 [6] Database Lookup  ──── not in list? ─────▶  ✗ Rejected: Invalid Docket
         │
         ▼ valid docket
 [7] Record persisted to PostgreSQL  ─────────▶  ✓ Accepted
```

All three rejection paths return structured JSON so your driver app can show the driver an actionable message instantly.

---

## Features

| Capability | Detail |
|---|---|
| **Blur detection** | Laplacian variance method via OpenCV — configurable threshold |
| **OCR** | EasyOCR (CPU mode by default, GPU-switchable) |
| **Docket extraction** | Regex-based, configurable for any LR format (default: `SSK\d+`) |
| **Database validation** | PostgreSQL lookup against a pre-loaded docket master list |
| **Persistent records** | Every accepted POC stored with timestamp for audit trail |
| **REST API** | FastAPI with auto-generated Swagger/OpenAPI docs |
| **Docker-ready** | Single `docker compose up` to run the full stack |

---

## Quick Start

### Option A — Docker (recommended)

```bash
git clone https://github.com/your-org/poc-validator.git
cd poc-validator

# Start PostgreSQL + API in one command
docker compose up --build

# Seed sample dockets (in a separate terminal)
docker compose exec api python scripts/seed_dockets.py
```

The API is live at **http://localhost:8000**  
Interactive docs at **http://localhost:8000/docs**

### Option B — Local Python

**Prerequisites:** Python 3.10+, PostgreSQL 13+

```bash
# 1. Clone and enter
git clone https://github.com/your-org/poc-validator.git
cd poc-validator

# 2. Create virtual environment
python -m venv venv
source venv/bin/activate       # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment
cp .env.example .env
# Edit .env with your PostgreSQL credentials

# 5. Seed the database with sample dockets
python scripts/seed_dockets.py

# 6. Start the server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

> **Note:** EasyOCR downloads English language model weights (~100 MB) on first startup. Docker builds pre-warm this so your first request is not slow.

---

## API Reference

### `POST /api/v1/upload-poc`

Upload a POC image for validation.

| Field  | Type   | Required | Description |
|--------|--------|----------|-------------|
| `file` | `File` | Yes      | Image file (JPEG, PNG, WEBP, BMP) |

#### Accepted

```json
{
  "status": "Accepted",
  "reason": "Docket validated successfully",
  "docket_id": "SSK1001",
  "record_id": 42,
  "image_path": "uploads/3fa85f64.jpg",
  "created_at": "2026-04-01T10:30:00+05:30"
}
```

#### Rejected — Blurry Image

```json
{
  "status": "Rejected",
  "reason": "Blurry Image",
  "blur_variance": 42.3
}
```

#### Rejected — No Docket Found

```json
{
  "status": "Rejected",
  "reason": "No Docket Found"
}
```

#### Rejected — Invalid Docket

```json
{
  "status": "Rejected",
  "reason": "Invalid Docket",
  "docket_id": "SSK9876"
}
```

### `GET /health`

```json
{ "status": "ok", "service": "POC Validation API" }
```

---

## Testing

### Using curl

```bash
# Happy path (image must contain a valid docket number, e.g. SSK1001)
curl -X POST http://localhost:8000/api/v1/upload-poc \
     -F "file=@/path/to/your/lr_image.jpg"

# Health check
curl http://localhost:8000/health
```

### Using Postman

1. Method: `POST` to `http://localhost:8000/api/v1/upload-poc`
2. Body → form-data → key: `file`, type: **File**
3. Select your LR image and click Send

### Using Swagger UI

Open **http://localhost:8000/docs** for a fully interactive sandbox.

---

## Configuration

All options are controlled via environment variables (copy `.env.example` to `.env`):

| Variable | Default | Description |
|---|---|---|
| `DB_HOST` | `localhost` | PostgreSQL host |
| `DB_PORT` | `5432` | PostgreSQL port |
| `DB_NAME` | `poc_validation` | Database name |
| `DB_USER` | `postgres` | DB username |
| `DB_PASSWORD` | `yourpassword` | DB password |
| `UPLOAD_DIR` | `uploads` | Directory where accepted images are stored |

### Blur Threshold

In `app/services/blur.py`:

```python
BLUR_THRESHOLD = 100.0   # lower = more permissive, higher = stricter
```

### Docket Pattern

In `app/services/extractor.py`:

```python
DOCKET_PATTERN = re.compile(r"SSK\d+", re.IGNORECASE)
```

Change this regex to match your organisation's LR number format:

| Format | Pattern |
|---|---|
| `SSK1001` (default) | `SSK\d+` |
| `DL-123456` | `DL-\d{6}` |
| `MH20241001` | `MH\d{8}` |

---

## Project Structure

```
poc_validator/
├── app/
│   ├── main.py                  # FastAPI app factory & lifespan
│   ├── config/
│   │   └── settings.py          # Pydantic settings (reads .env)
│   ├── database/
│   │   ├── db.py                # SQLAlchemy engine & session
│   │   ├── models.py            # ORM models: valid_dockets, poc_records
│   │   └── crud.py              # DB helper functions
│   ├── services/
│   │   ├── blur.py              # Laplacian variance blur detection
│   │   ├── ocr.py               # EasyOCR text extraction
│   │   └── extractor.py         # Regex docket number extractor
│   └── api/
│       └── routes.py            # POST /upload-poc endpoint
├── scripts/
│   └── seed_dockets.py          # Seed valid_dockets with test data
├── uploads/                     # Accepted images saved here (git-ignored)
├── Dockerfile
├── docker-compose.yml
├── .env.example
├── requirements.txt
└── CONTRIBUTING.md
```

---
## 🖥️ Streamlit Dashboard UI

### Main Dashboard
![Dashboard UI](Dashboard%20UI.png)

### Alternate View
![UI](UI.png)
---
## Database Schema

```sql
-- Master list of pre-approved docket IDs (loaded from your TMS / manifest)
CREATE TABLE valid_dockets (
    id        SERIAL PRIMARY KEY,
    docket_id VARCHAR UNIQUE NOT NULL
);

-- Audit trail of every accepted POC submission
CREATE TABLE poc_records (
    id         SERIAL PRIMARY KEY,
    docket_id  VARCHAR      NOT NULL,
    image_url  VARCHAR      NOT NULL,
    status     VARCHAR      NOT NULL DEFAULT 'Accepted',
    created_at TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);
```

Tables are created automatically on server startup.

---

## Roadmap

- [ ] Configurable docket pattern via environment variable (no code change needed)
- [ ] Bulk docket upload endpoint (CSV import)
- [ ] Webhook / callback on Accepted / Rejected events
- [ ] Multi-language OCR support (Hindi, Tamil, Telugu, etc.)
- [ ] S3 / Azure Blob image storage backend
- [ ] Driver-facing mobile SDK (Android / React Native)
- [ ] TMS integration connectors (SAP TM, Oracle TMS, Logi-Sys)

---

## Contributing

Contributions from logistics engineers and developers are welcome.  
See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

---

## License

[MIT](LICENSE) — free for commercial and non-commercial use.

---

## Contact

Have a logistics integration in mind? Open a [GitHub Discussion](../../discussions) or raise an [issue](../../issues).
