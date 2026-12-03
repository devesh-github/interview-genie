"""Isolate automated tests from deployment runtime settings."""

import os

TEST_ENVIRONMENT = {
    "IG_FRONTEND_ORIGIN": "http://localhost:5173",
    "IG_SECURE_COOKIE": "0",
    "IG_ENFORCE_QUOTA": "0",
    "IG_ALLOW_REGISTRATION": "1",
    "IG_PRODUCTION": "0",
    "IG_SERVE_FRONTEND": "0",
    "IG_AI_USER_DAILY": "6",
    "IG_AI_GLOBAL_DAILY": "12",
}

# Apply before test modules import application configuration.
for key, value in TEST_ENVIRONMENT.items():
    os.environ[key] = value
