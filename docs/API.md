# Anime AI — API Reference

Base URL: `/api/v1`  
Interactive OpenAPI / Swagger UI: `http://localhost:8000/docs`

All protected routes accept either an `Authorization: Bearer <token>` header or the `HttpOnly` cookie `anime_ai_token`.

## Health & Capabilities

### `GET /health`
Returns service health, active `ai_provider` (`fal` | `replicate` | `demo`), `is_demo_mode`, and `storage_backend`.

### `GET /api/v1/capabilities`
Returns runtime limits, demo banner text (if active), supported upload formats (`MP4`, `MOV`, `WebM`), resolutions (`720p`–`2160p`), 9 processing stages, and Free/Premium plan specs.

### `GET /api/v1/styles`
Returns all 10 anime style presets with IDs, taglines, default prompts, color accents, and recommended use cases.

## Authentication

- `POST /api/v1/auth/register` — `{ full_name, email, password }` → creates user with 100 starter credits, sets cookie, returns `{ access_token, user }`.
- `POST /api/v1/auth/login` — `{ email, password }` → returns `{ access_token, user }`.
- `POST /api/v1/auth/logout` — clears auth cookie.
- `GET /api/v1/auth/me` — returns authenticated user profile.

## Video Uploads & Storage

- `POST /api/v1/videos/upload` — `multipart/form-data` with field `file` (`.mp4`, `.mov`, `.webm`). Runs `ffprobe` server-side to verify duration, resolution, FPS, codec, and audio presence.
- `GET /api/v1/videos` — lists user's active uploaded videos with signed preview URLs.
- `GET /api/v1/videos/{video_id}` — returns metadata and signed URL for one upload.
- `GET /api/v1/storage/local/{storage_key}?expires=...&sig=...` — HMAC-signed local streaming/download endpoint (disabled when `STORAGE_BACKEND=s3`).

## Conversion Jobs

- `POST /api/v1/jobs` — creates & queues a conversion job:
  ```json
  {
    "video_id": "abc123",
    "style_id": "japanese-anime",
    "prompt": "Convert this video into a beautiful Japanese anime...",
    "target_resolution": "1080p",
    "preserve_audio": true,
    "trim_start": 0,
    "trim_end": 12.5
  }
  ```
  Enforces plan duration limits, monthly quota, 1440p/4K Premium gating, and credit balance.
- `GET /api/v1/jobs` — lists recent jobs for the user.
- `GET /api/v1/jobs/{job_id}` — full job state including 9-stage progress, ETA, logs, preview URLs, and signed download URLs (`main`, `no_audio`, optional `1080p`).
- `GET /api/v1/jobs/{job_id}/events?token=<jwt>` — Server-Sent Events (`event: update`) stream pushing real-time stage/progress updates until completion or failure.
- `POST /api/v1/jobs/{job_id}/retry` — retries a `failed` job.
- `DELETE /api/v1/jobs/{job_id}` — deletes job record and associated stored output/preview files.

## Dashboard & Billing

- `GET /api/v1/dashboard/summary` — returns user profile, plan limits, job counts, recent jobs, and recent credit ledger entries.
- `GET /api/v1/billing/plans` — returns Free & Premium plan metadata.
- `POST /api/v1/billing/checkout` — creates a Stripe Checkout subscription session when Stripe keys are set.
- `POST /api/v1/billing/webhook` — verifies `Stripe-Signature` and upgrades user to Premium + adds monthly credits on `checkout.session.completed`.
