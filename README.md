# InterviewGenie

An AI-powered interview preparation platform that generates personalized interview questions, evaluates candidate answers and tracks learning progress.

## Project Objectives

- Provide personalized technical interview preparation.
- Deliver structured AI-generated feedback.
- Track candidate strengths and improvement areas.
- Enable continuous and adaptive learning.
- Maintain a zero-cost, local-first development approach.

## Current Features — Sprint 3

### Candidate Profile
- Create and update candidate profiles.
- Configure target role, experience and target company.
- Manage technical skills, proficiency and interview priorities.

### Daily Interview Questions
- Generate five personalized interview questions.
- Adapt questions to candidate skills and experience.
- Maintain question history.
- Cache daily questions to reduce AI usage.

### AI Answer Evaluation
- Submit and store interview answers.
- Generate structured AI evaluations.
- Display strengths and actionable improvement suggestions.
- Provide suggested model answers.
- Maintain answer attempt history.
- Reuse cached evaluations for identical answers.
- Preserve submitted answers when AI evaluation fails.
- Support explicit evaluation retries.

### Daily Progress
- Total daily questions.
- Answered and evaluated questions.
- Remaining questions.
- Completion percentage.
- Average evaluation score.

## Technology Stack

| Layer | Technology |
|---|---|
| Frontend | React, TypeScript, Vite |
| Backend | Python, FastAPI |
| Database | SQLite |
| ORM | SQLAlchemy |
| Validation | Pydantic |
| AI Provider | Google Gemini |
| AI SDK | google-genai |
| Testing | pytest |
| CI | GitHub Actions |
| Version Control | Git and GitHub |

## Architecture

React Frontend → FastAPI Routes → Service Layer → Repository Layer → SQLite

The service layer communicates with Gemini through a provider abstraction.

The architecture separates user interface components, API endpoints, business logic, database access and AI provider integration.

## Evaluation Rubric

| Dimension | Weight |
|---|---|
| Technical accuracy | 40% |
| Depth | 25% |
| Clarity | 15% |
| Practical application | 20% |

Each dimension is scored from 0 to 10.

The backend calculates the weighted overall score. The current rubric version is 1.0.

AI-generated evaluations are intended for interview practice and may contain inaccuracies.

## Local Development

Clone the repository:

```powershell
git clone https://github.com/devesh-github/interview-genie.git
cd interview-genie
```

### Backend Setup

```powershell
cd backend

python -m venv .venv

.\.venv\Scripts\Activate.ps1

python -m pip install -r requirements.txt
```

Configure a local environment file with the Gemini API key and supported model identifier required by the backend configuration.

Never commit API credentials or local environment files.

Start the backend:

```powershell
python -m uvicorn app.main:app --reload
```

Backend: http://localhost:8000

API documentation: http://localhost:8000/docs

### Frontend Setup

Open a separate terminal:

```powershell
cd frontend

npm install

npm run dev
```

Frontend: http://localhost:5173

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | /api/profile | Retrieve profile |
| PUT | /api/profile | Save profile |
| GET | /api/skills | List skills |
| POST | /api/skills | Add skill |
| DELETE | /api/skills/{id} | Remove skill |
| GET | /api/questions/today | Retrieve today's questions |
| POST | /api/questions/generate | Generate daily questions |
| POST | /api/questions/{question_id}/answers | Submit and evaluate answer |
| GET | /api/questions/{question_id}/answers | Retrieve answer history |
| GET | /api/answers/{answer_id} | Retrieve saved answer |
| POST | /api/answers/{answer_id}/evaluate | Retry evaluation |
| GET | /api/questions/today/progress | Retrieve daily progress |

## Testing

Run backend tests:

```powershell
cd backend
python -m pytest -v
```

Run frontend production build:

```powershell
cd frontend
npm run build
npm run lint --if-present
```

Automated AI-related tests use mocked providers to avoid live API requests and quota consumption.

## AI Usage and Cost Management

InterviewGenie follows a zero-cost development policy.

- Use available free-tier AI access only.
- Do not activate paid billing or trial subscriptions.
- Cache generated questions and successful evaluations.
- Avoid automatic AI calls during application startup.
- Use mocked AI providers in automated tests.
- Retry failed evaluations only through explicit user actions.

A normal practice session with five new questions and five new answers requires six logical AI requests, subject to provider availability and free-tier limits.

## Security and Privacy

- Keep API credentials in local environment files.
- Do not commit SQLite databases containing candidate information.
- Do not expose credentials in application
## Sprint 4 - Adaptive Learning

- Historical skill performance analytics.
- Automatic weakness detection.
- Skill mastery classification.
- Personalized learning recommendations.
- Adaptive question allocation and difficulty.
- React learning insights dashboard.
- Zero additional AI calls for analytics.

New API: GET /api/learning/insights

See [Sprint 4 documentation](docs/sprint-4-adaptive-learning.md).

## Sprint 5 - Performance Dashboard

Historical scores, completion, practice streaks and readiness indicators. See [Sprint 5 documentation](docs/sprint-5-performance-dashboard.md).

## Sprint 6 — Authentication

See [authentication and migration instructions](docs/sprint-6-authentication.md).

## Sprint 7 - Deployment and Scheduling

- Single-server React and FastAPI deployment.
- Configurable persistent SQLite storage.
- Account-specific daily practice scheduling.
- Time-zone-aware in-app reminders.
- Per-user and global AI request limits.
- Production configuration safeguards.
- Registration controls.
- Automated test environment isolation.

Local deployment is supported without additional hosting costs.
Public cloud deployment remains pending verification of a
suitable free hosting provider.

See:
- [Deployment guide](docs/sprint-7-deployment.md)
- [Scheduling guide](docs/sprint-7-scheduling.md)

## Sprint 8 - Interactive Mock Interviews

- Personalized timed interview sessions.
- Technical, behavioral and mixed interview modes.
- Persistent answers and interview recovery.
- AI-powered evaluation and cached reports.
- Existing authentication and AI quota safeguards.

See [Sprint 8 documentation](docs/sprint-8-mock-interviews.md).

All eight planned feature sprints are implemented.
Final product stabilization and public hosting remain pending.

## Local release v1.0.0

Start the application from the repository root:

    .\Start-InterviewGenie.ps1

Open http://localhost:8001.

Create a database backup:

    .\Backup-InterviewGenie.ps1

See [v1.0.0 release notes](docs/release-v1.0.0.md)
for startup options, recovery instructions and known limitations.
