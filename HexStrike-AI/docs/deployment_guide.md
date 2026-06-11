# HexStrike Fusion v2 — Deployment Guide

## Prerequisites

- **Python:** 3.11+
- **Node.js:** 18+ (for frontend build)
- **PostgreSQL:** 14+ (production) or SQLite (development)
- **Git**

---

## 1. Clone and Setup

```bash
git clone https://github.com/your-org/hexstrike-ai.git
cd hexstrike-ai
```

### Python Environment

```bash
python -m venv .venv
source .venv/bin/activate    # Linux/Mac
.venv\Scripts\activate       # Windows

pip install -e ".[dev]"
```

### Environment Configuration

```bash
cp .env.example .env
```

Edit `.env` with your configuration:

```env
# Application
ENVIRONMENT=development       # development | staging | production | test
DEBUG=true
LOG_LEVEL=INFO

# Database
DATABASE_URL=postgresql://user:pass@localhost:5432/hexstrike
# Or for SQLite (auto-fallback):
# DATABASE_URL=sqlite:///hexstrike.db

# API
API_HOST=0.0.0.0
API_PORT=8000

# LLM Providers (optional)
NVIDIA_API_KEY=your-key-here
OPENAI_API_KEY=your-key-here

# Security
SECRET_KEY=change-me-in-production
```

---

## 2. Database Setup

### PostgreSQL (Production)

```bash
# Create database
createdb hexstrike

# Run migrations
alembic upgrade head
```

### SQLite (Development)

No setup needed — the application will auto-create `hexstrike.db` when PostgreSQL is unavailable.

---

## 3. Backend

### Development

```bash
python -m uvicorn hexstrike.api.app:create_app --factory --reload --port 8000
```

### Production

```bash
python -m uvicorn hexstrike.api.app:create_app --factory --host 0.0.0.0 --port 8000 --workers 4
```

The API will be available at `http://localhost:8000`:
- API docs (Swagger): `http://localhost:8000/docs`
- API docs (ReDoc): `http://localhost:8000/redoc`
- Health check: `http://localhost:8000/health`

---

## 4. Frontend

### Development

```bash
cd frontend
npm install
npm run dev
```

The dashboard will be available at `http://localhost:5173`.

### Production Build

```bash
cd frontend
npm run build
```

Static files are output to `frontend/dist/`. Serve them with any static file server or integrate into the FastAPI app.

---

## 5. Running Tests

```bash
# All tests
python -m pytest tests/ -v

# Unit tests only
python -m pytest tests/unit/ -v

# Integration tests only
python -m pytest tests/integration/ -v

# With coverage
python -m pytest tests/ -v --cov=hexstrike --cov-report=html
```

---

## 6. Docker (Optional)

```bash
# Build
docker build -f docker/Dockerfile -t hexstrike-ai .

# Run
docker run -p 8000:8000 --env-file .env hexstrike-ai
```

---

## 7. Production Checklist

- [ ] Set `ENVIRONMENT=production`
- [ ] Set `DEBUG=false`
- [ ] Configure a strong `SECRET_KEY`
- [ ] Use PostgreSQL (not SQLite)
- [ ] Run `alembic upgrade head` for migrations
- [ ] Configure CORS origins (do not use `["*"]` in production)
- [ ] Set up HTTPS via reverse proxy (nginx/Caddy)
- [ ] Enable rate limiting
- [ ] Configure log aggregation (e.g., ELK, Datadog)
- [ ] Set up database backups

---

## 8. Troubleshooting

### PostgreSQL connection fails
The application automatically falls back to SQLite. Check the console for:
```
WARNING: PostgreSQL connection failed, falling back to SQLite
```

### Frontend can't connect to backend
Ensure CORS is configured and the backend is running on port 8000. The frontend defaults to `http://localhost:8000/api/v1`.

### Alembic migration errors
If schema is out of sync, regenerate:
```bash
alembic revision --autogenerate -m "update schema"
alembic upgrade head
```
