# Sprint 4 — Adaptive learning

`GET /api/learning/insights` returns skill insights, weighted average scores, focus skills and a five-slot practice plan (empty when no skills exist).

The engine uses the latest successfully evaluated attempt per question, rubric 1.0, a 90-day question history and double weight for questions less than 30 days old. Three distinct evaluations are required for mastery classification. Active skills are matched by normalized names. Mastery is a heuristic, not a validated assessment.

The React dashboard refreshes after skill changes and answer actions. It does not call Gemini. The practice plan applies to new daily sets; cached questions are preserved. Invalid AI allocations are rejected without an automatic retry.

No new dependencies, database migrations or additional logical AI requests are required. Automated AI tests use mocks.
