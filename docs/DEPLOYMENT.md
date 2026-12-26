# Production Deployment Guide

## Recommended Production Topology

1. **Frontend (Next.js)**: Deploy to **Vercel** (set `NEXT_PUBLIC_API_URL=https://api.yourdomain.com/api/v1`).
2. **Backend API (FastAPI)**: Deploy `backend/Dockerfile` on **Railway**, **Render**, **Fly.io**, or **AWS ECS** with HTTPS enabled.
3. **Database**: Managed **PostgreSQL 16** (Neon, Supabase, RDS). Run Alembic migrations in CI/CD before rolling updates.
4. **Queue & Broker**: Managed **Redis 7** (Upstash, ElastiCache, Railway Redis).
5. **Workers**: Separate **Celery Worker** and **Celery Beat** services running the same backend image:
   - Worker: `celery -A app.celery_app.celery_app worker --loglevel=info --concurrency=2`
   - Beat (single replica only!): `celery -A app.celery_app.celery_app beat --loglevel=info`
6. **Object Storage**: **Cloudflare R2** or **AWS S3** (`STORAGE_BACKEND=s3`). Required in multi-container deployments so the worker and API share files and external AI providers (fal.ai / Replicate) receive fast presigned URLs.

## Required Production Environment Variables

- `ENVIRONMENT=production`
- `COOKIE_SECURE=true`
- `COOKIE_SAMESITE=none` (if frontend and API live on different top-level domains) or `lax` (same root domain via `api.` subdomain)
- `JWT_SECRET_KEY` (unique 64-hex random string)
- `CORS_ORIGINS=https://yourdomain.com`
- `STORAGE_BACKEND=s3`, `S3_BUCKET`, `S3_ENDPOINT_URL` (for R2/MinIO), `S3_ACCESS_KEY_ID`, `S3_SECRET_ACCESS_KEY`
- `FAL_KEY` or `REPLICATE_API_TOKEN`
- `ALLOW_DEMO_MODE=false` (recommended in production so users are never charged for demo filters)

## Stripe Webhook Setup

1. Create a recurring `$29/month` Product/Price in Stripe Dashboard → copy `price_...` into `STRIPE_PREMIUM_PRICE_ID`.
2. Add webhook endpoint `https://api.yourdomain.com/api/v1/billing/webhook` subscribed to `checkout.session.completed`.
3. Copy signing secret into `STRIPE_WEBHOOK_SECRET`.

## Retention & Cost Hygiene

- Add an S3/R2 bucket lifecycle rule matching `work/` (delete after 1 day) and `uploads/`/`outputs/` (delete after 8 days) as a safety net behind the hourly `cleanup_expired_assets` Celery Beat task.
- Set `worker_prefetch_multiplier=1` (already configured) so heavy 4K jobs do not starve fast 720p jobs.
- For large user volume, split Celery queues into `default` and `gpu_4k` for independent autoscaling.
