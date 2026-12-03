# Sprint 7.1 deployment preparation

Build frontend with npm run build. From backend run uvicorn app.main:app with IG_SERVE_FRONTEND=1. Production requires IG_PRODUCTION=1, IG_FRONTEND_ORIGIN=https://your-real-host, IG_SECURE_COOKIE=1, IG_ENFORCE_QUOTA=1 and IG_DATABASE_PATH pointing to persistent storage. Use one worker. Close registration with IG_ALLOW_REGISTRATION=0 after creating accounts. Do not expose plain HTTP publicly. Default local development remains unchanged.

Quota reservations count attempted logical provider calls including failures, UTC day, default 6 per user and 12 globally. Enable locally with IG_ENFORCE_QUOTA=1. Limits are application policy, not verified Gemini allowance. SDK retries may consume additional provider requests. Back up SQLite with its backup API or while stopped. Never commit database or keys. Hosting and scheduling are pending; do not expose publicly yet.
