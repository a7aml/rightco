"""Run the app with a scripted agent and a throwaway database, so nothing calls OpenAI.

docker run -d --rm --name rightco-test-db -p 127.0.0.1:54329:5432 -e POSTGRES_PASSWORD=rightco
    -e POSTGRES_DB=rightco postgres:17.6-alpine
python -m scripts.demo_server
"""

import os
import secrets
from pathlib import Path

# Set before the app is imported, so the real keys and database in .env are never used.
os.environ.update(
    OPENAI_API_KEY="demo",
    OPENAI_MODEL="gpt-6-luna",
    OPENAI_TRANSCRIBE_MODEL="gpt-transcribe",
    MOCK_AI="true",
    DATABASE_URL="postgresql://postgres:rightco@127.0.0.1:54329/rightco",
    FRONTEND_URLS="http://localhost:5173",
    JWT_SECRET=secrets.token_urlsafe(48),
    COOKIE_SECURE="false",
)

import uvicorn
from alembic import command
from alembic.config import Config

from app import main

if __name__ == "__main__":
    ini = Path(__file__).parent.parent / "alembic.ini"
    command.upgrade(Config(ini), "head")
    uvicorn.run(main.app, port=8000)
