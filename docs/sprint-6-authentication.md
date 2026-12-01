# Sprint 6 — Authentication

Local authentication uses Argon2id and opaque 24-hour server-side sessions. Only session hashes are stored. State-changing requests require the configured Origin and a custom header. Register and login are limited to ten attempts per minute per IP in one process. Email ownership is not verified. Password recovery is not implemented. Do not deploy publicly until production security review, HTTPS, abuse controls and quota protection are complete.

Stop the backend and back up the SQLite database (including any WAL files) before startup. Startup adds ownership without deleting data. Register your account, stop the server, then run `python -m app.database.claim_profile PROFILE_ID EMAIL` from backend to explicitly assign an unowned profile. Never assign a profile without verifying its owner. New accounts have no access to legacy data by default.

Local frontend origin defaults to http://localhost:5173. Production requires IG_FRONTEND_ORIGIN and IG_SECURE_COOKIE=1 and HTTPS. No extra AI calls.
