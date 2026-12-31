# Rightco

**Find the co-founder you actually need.**

Founders often look for the wrong person. Someone who built a whole app alone asks for another
developer, when the missing piece is someone who can sell.

Rightco is an AI agent that interviews founders, works out who they really need, and suggests people
who fit. The AI suggests, and people decide.

[![The Rightco landing page](docs/images/landing.png)](docs/rightco-demo-voice.mp4)

**[Watch the 2-minute demo](docs/rightco-demo-voice.mp4)** ·
**[Technical documentation (PDF)](docs/right-co-technical-documentation.pdf)** ·
[Safety](docs/SAFETY.md) · [Security](docs/SECURITY.md)

## How it works

```mermaid
flowchart TD
    A([Founder signs up]) --> B[AI interviews the founder<br/>by text or voice]
    B --> C[AI writes a profile<br/>with the real need]
    C --> D{Founder edits<br/>and confirms}
    D --> E[AI suggests up to five people<br/>and explains why]
    E --> F{Founder chooses<br/>whom to contact}
    F --> G{Other person<br/>agrees?}
    G -->|No| E
    G -->|Yes| H[AI asks the other person<br/>five questions at most]
    H --> I[Both read a short<br/>summary of the fit]
    I --> J{Founder decides}
    J -->|Not a fit| E
    J -->|Yes| K([Co-founders:<br/>private chat opens])

    classDef ai fill:#bfdcfb,stroke:#00316b,color:#00316b
    classDef person fill:#ffe07a,stroke:#00316b,color:#00316b
    class B,C,E,H ai
    class D,F,G,J person
```

Blue steps are done by the AI. Yellow steps need a person's decision.

| The conversation | What the founder really needs |
|---|---|
| ![A chat with Rightco AI, beside its notes](docs/images/chat.png) | ![A finished profile with the real need highlighted](docs/images/profile.png) |

## Stack

| Part | Technology |
|---|---|
| Frontend | React, TypeScript, Vite, plain CSS |
| Backend | Python, FastAPI, Pydantic |
| Database | PostgreSQL on Supabase, with Row Level Security |
| AI | OpenAI `gpt-6-luna`, and `gpt-transcribe` for voice |
| Login | Argon2id passwords, 15-minute JWT, rotating refresh token |
| Tests | pytest and Vitest, with a mocked OpenAI |

```mermaid
flowchart LR
    U[Browser<br/>React] -->|/api| B[Backend<br/>FastAPI]
    B --> D[(PostgreSQL)]
    B --> O[OpenAI]
```

The browser never talks to OpenAI or the database. The backend checks who is asking, and checks every
AI answer before saving it.

## Safety and security

- The AI cannot share a profile, contact anyone or make a decision by itself.
- Only a co-founder can read a profile's money details. Nobody sees an email address.
- What people write reaches the AI as data, never as instructions.
- For signs of distress or danger, the app shows a fixed text and a way to reach a human reviewer.
- Requests and daily AI spending are limited. Users can download or delete their data.

## Run it for free

Test mode uses scripted answers and a throwaway database, so it needs no OpenAI key. You need
Python 3.14, Node.js 24 and Docker. These commands are for Windows PowerShell.

**1. Database and backend**

```powershell
docker run -d --rm --name rightco-test-db -p 127.0.0.1:54329:5432 -e POSTGRES_PASSWORD=rightco -e POSTGRES_DB=rightco postgres:17.6-alpine
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements-dev.txt
python -m scripts.demo_server
```

**2. Frontend, in a second terminal**

```powershell
cd frontend
npm ci
npm run dev
```

**3. Mock people for the search, in a third terminal**

```powershell
cd backend
.venv\Scripts\activate
$env:DATABASE_URL = "postgresql://postgres:rightco@127.0.0.1:54329/rightco"
$env:OPENAI_API_KEY = "demo"
$env:FRONTEND_URLS = "http://localhost:5173"
$env:JWT_SECRET = [guid]::NewGuid().ToString("N") + [guid]::NewGuid().ToString("N")
python -m scripts.load_mock_people
```

Open http://localhost:5173 and sign up with a made-up email. Any four answers finish the profile. To
log in as the other person, use a mock login from `table.txt`, which step 3 creates.

**Tests:** run `npm test` in `frontend`. In `backend`, set `TEST_DATABASE_URL` to the database address
above and run `python -m pytest`.

## Status

Rightco is a working prototype. The search suggests only mock people, who are clearly marked in the
app. Emails are not verified, and there is no password reset yet.
