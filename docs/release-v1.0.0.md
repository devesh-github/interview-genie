# InterviewGenie v1.0.0

First local release: profile and skills, daily questions, answer evaluation, adaptive learning, analytics, authentication, scheduling and timed mock interviews.

## Run locally

From the repository root in PowerShell, with backend dependencies installed in `backend/.venv` and Gemini configured locally:

```powershell
.\Start-InterviewGenie.ps1
```

Open http://localhost:8001. Use `-Build` to rebuild the frontend, `-AllowRegistration` to enable registration, or `-Port 8002` to change ports. Stop with Ctrl+C.

## Backup and recovery

Run `.\Backup-InterviewGenie.ps1`. Backups are stored in `$HOME/InterviewGenie-Backups`. They contain private data and are not encrypted. Stop all application processes before restoring. Verify the backup first, then run:

```powershell
& .\backend\.venv\Scripts\python.exe scripts/database_tools.py verify "FULL_BACKUP_PATH"
& .\backend\.venv\Scripts\python.exe scripts/database_tools.py restore "FULL_BACKUP_PATH"
```

Confirm the target path before typing RESTORE. Existing databases receive a safety backup.

## Validation

Run `python -m pytest -q` from backend with its virtual environment active; run `npm run build` and `npm run lint` from frontend. Automated AI calls are mocked.

## Limitations

Local single-worker use only; public hosting is not validated. Free Gemini availability is subject to provider limits. Startup enables six logical AI calls per account and twelve globally per UTC day. Reminders require an open application; mock answers require explicit saving. No email verification or password reset. Session expiry may require manual sign-in. AI feedback is advisory. Foreign-key enforcement and provider timeout hardening remain outstanding.
