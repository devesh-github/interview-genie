# Sprint 8 - Interactive Mock Interviews

## Features

- Personalized five-question mock interviews.
- Technical, behavioral and mixed interview modes.
- Easy, medium, hard and adaptive difficulty.
- Configurable 15, 30 and 45-minute sessions.
- Server-enforced interview deadlines.
- Persistent answers and session recovery.
- Interview history and cached evaluation reports.
- Account-specific interview isolation.

## AI usage

A completed mock interview targets two logical AI requests:

1. Generate interview questions.
2. Evaluate submitted answers.

Saving answers, navigation, timers and reviewing reports
do not require AI requests.

Existing per-user and global quota limits apply.
Failed requests and retries can consume additional quota.

## Scoring

Each question is scored out of 10.
Unanswered questions contribute zero.
The overall score is the average across all five questions.

Mock interview results are separate from daily practice analytics.

## API endpoints

- POST /api/mock-interviews
- GET /api/mock-interviews
- GET /api/mock-interviews/{id}
- PUT /api/mock-interviews/{id}/answers/{position}
- POST /api/mock-interviews/{id}/finish
- POST /api/mock-interviews/{id}/evaluate

All endpoints require authentication.

## AI response reliability

Evaluation prompts specify the required JSON structure.
Standard objects, single-object arrays and double-encoded
objects are supported by response normalization.

Strict validation remains enabled.
Invalid scores and malformed reports are rejected.

Diagnostic logging excludes prompts, answers and API keys.

## Limitations

- Answers require explicit saving.
- Closing the browser does not pause the timer.
- History is limited to the latest 100 interviews.
- Single-process deployment is currently supported.
- Public cloud deployment remains pending.
- Automated tests mock all AI requests.
- Additional security and concurrency testing is required.
