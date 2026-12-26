# Anime AI — Video to Anime Converter

A full-stack, mobile-first AI video transformation platform built with **Next.js 15 + Tailwind CSS**, **FastAPI**, **PostgreSQL**, **Redis + Celery**, **FFmpeg**, **S3-compatible storage**, and server-side **fal.ai / Replicate** video-to-video + **Real-ESRGAN** 4K upscaling adapters.

> **Mobile Preview:** Enable **GitHub Pages** (`Settings → Pages → Deploy from branch: main → /docs`) to open the interactive 8-page browser preview on your phone!

## Key Capabilities

- **10 Anime Styles** + optional custom prompt (Japanese Anime, Studio Ghibli-inspired, 3D Anime, Realistic Anime, Manga Style, Cartoon Anime, Cyberpunk Anime, Dark Anime, Watercolor Anime, Fantasy Anime)
- **8 Responsive Pages**: Home (`/`), Upload (`/upload`), Styles (`/styles`), Processing Dashboard (`/jobs/[id]`), Before/After Comparison (`/compare/[id]`), Download (`/download/[id]`), User Dashboard (`/dashboard`), Auth (`/auth`)
- **Preservation Pipeline**: Original duration, frame rate, camera/body motion consistency (segmented processing + locked seed + FFmpeg `deflicker`), and synced original audio remuxing (plus optional audio-free download)
- **Genuine 4K AI Upscaling**: Runs Real-ESRGAN frame upscaling when source resolution < target (`1440p` / `2160p`), gated behind the Premium plan
- **Clearly Labeled Demo Mode**: When neither `FAL_KEY` nor `REPLICATE_API_TOKEN` is configured, conversions transparently fall back to FFmpeg preview stylization filters with an explicit on-video `DEMO PREVIEW - NOT AI CONVERSION` badge and UI warning banner
- **Persistence & Security**: Refresh-safe job state in PostgreSQL with live SSE progress updates, HMAC-signed local download URLs or presigned S3 URLs, bcrypt password hashing, JWT cookies/Bearer auth, and hourly Celery Beat retention cleanup

## Quick Start (Docker Compose)

1. Copy the environment template:
   ```bash
   cp .env.example .env
   ```
2. Set a strong `JWT_SECRET_KEY`:
   ```bash
   openssl rand -hex 32
   ```
3. (Optional) Add `FAL_KEY` or `REPLICATE_API_TOKEN` to `.env` to enable **real AI conversion & Real-ESRGAN 4K upscaling**. Leave blank to run in clearly labeled **Demo Mode**.
4. Start the entire stack:
   ```bash
   docker compose up --build
   ```
5. Open:
   - Frontend: `http://localhost:3000`
   - FastAPI Swagger docs: `http://localhost:8000/docs`
   - Health check: `http://localhost:8000/health`

## Local Development Without Docker

### Backend
```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
# Ensure PostgreSQL, Redis, and FFmpeg are installed locally
uvicorn app.main:app --reload --port 8000
# Separate terminals:
celery -A app.celery_app.celery_app worker --loglevel=info
celery -A app.celery_app.celery_app beat --loglevel=info
```

### Frontend
```bash
cd frontend
npm install
NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1 npm run dev
```

## AI Provider Configuration (Backend Only)

Never place AI keys in `NEXT_PUBLIC_*` variables. Configure them exclusively in backend `.env`:

- **fal.ai** (`FAL_KEY`): Uses `fal-ai/animatediff-v2v` for video-to-video stylization and `fal-ai/video-upscaler` (Real-ESRGAN) for upscaling.
- **Replicate** (`REPLICATE_API_TOKEN`): Uses `philz1337x/video-style-transfer` for stylization and `lucataco/real-esrgan-video` for upscaling.
- **Demo Mode**: Active when `AI_PROVIDER=demo` or when no API key is present (`ALLOW_DEMO_MODE=true`).

## Monetization & Limits

| Plan | Price | Max Clip | Monthly Jobs | Credits | Resolutions | Retention |
| --- | --- | --- | --- | --- | --- | --- |
| Free | $0 | 30s | 5 | 100 starter | 720p, 1080p | 24h |
| Premium | $29/mo | 5 min | 120 | 2,000/mo | Up to 1440p & 2160p 4K | 7 days |

Automatic refunds restore user credits if a job fails during processing.

## Automated Tests & CI

### Backend (pytest)
```bash
cd backend
pip install -r requirements-dev.txt
pytest --cov=app --cov-report=term-missing
```
Tests run against an isolated temporary SQLite database and temp storage directory with external AI APIs and `ffprobe`/`ffmpeg` calls mocked where appropriate.

### Frontend (Vitest + React Testing Library)
```bash
cd frontend
npm install
npm run typecheck
npm test
```

A GitHub Actions workflow is included at `.github/workflows/ci.yml` to run backend tests, frontend typecheck, Vitest tests, and `next build` on every push and pull request.

## Documentation

- [REST & SSE API Reference](docs/API.md)
- [Production Deployment Guide](docs/DEPLOYMENT.md)
