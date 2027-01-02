# Right.co

**Find the co-founder you actually need.**

Founders often look for the wrong person. Someone who built a whole app alone asks for another
developer, when the missing piece is someone who can sell.

Right.co is an AI agent that interviews founders, works out who they really need, and suggests people
who fit. It also says what is **still unknown** about each person, and asks them about it. The AI
suggests, and people decide.

[![The Right.co landing page](docs/images/landing.png)](docs/rightco-demo-voice.mp4)

**[Watch the 2-minute demo](docs/rightco-demo-voice.mp4)** (it shows an earlier version) ·
**[Technical documentation (PDF)](docs/right-co-technical-documentation.pdf)** ·
[Safety](docs/SAFETY.md) · [Security](docs/SECURITY.md)

**Try it without an account:** open `/demo`. You play Maya, a sample founder, and every visitor gets a
new demo. Maya's answers are ready, and the AI's replies are live.

## How it works

```mermaid
flowchart TD
    A([Founder signs up]) --> B[AI interviews the founder<br/>by text or voice]
    B --> C[AI writes a profile<br/>with the real need]
    C --> D{Founder edits<br/>and confirms}
    D --> E[AI suggests the best two people<br/>without names, and says<br/>what is still unknown]
    E --> F{Founder chooses<br/>whom to contact}
    F --> G{Other person<br/>agrees?}
    G -->|No| E
    G -->|Yes| H[AI asks the other person about<br/>what is still unknown,<br/>five questions at most]
    H --> I[Both read a short<br/>summary of the fit]
    I --> J{Do both<br/>say yes?}
    J -->|No| E
    J -->|Yes| K([Private chat opens,<br/>names stay hidden])

    classDef ai fill:#bfdcfb,stroke:#00316b,color:#00316b
    classDef person fill:#ffe07a,stroke:#00316b,color:#00316b
    class B,C,E,H ai
    class D,F,G,J person
```

Blue steps are done by the AI. Yellow steps need a person's decision.

**Sample people** are invented, so nobody is there to click. The app agrees, answers and says yes for
them, and only for them. A real person always clicks.

| The conversation | What the founder really needs |
|---|---|
| ![A chat with Right.co AI, beside its notes](docs/images/chat.png) | ![A finished profile with the real need highlighted](docs/images/profile.png) |

| What is still unknown | Both people decide |
|---|---|
| ![Matches without names, each with what is still unknown](docs/images/matches.png) | ![The interview summary with a yes and a no button](docs/images/decide.png) |

The screenshots use test mode, so a script wrote the AI's text.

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
- Other people see "Person A", never a name or an email address. The AI is told to refuse such
  requests.
- Nobody else can read a profile's money details, even after both people say yes.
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

**3. Sample people for the search, in a third terminal**

```powershell
cd backend
.venv\Scripts\activate
$env:DATABASE_URL = "postgresql://postgres:rightco@127.0.0.1:54329/rightco"
$env:OPENAI_API_KEY = "demo"
$env:FRONTEND_URLS = "http://localhost:5173"
$env:JWT_SECRET = [guid]::NewGuid().ToString("N") + [guid]::NewGuid().ToString("N")
python -m scripts.load_mock_people
python -m scripts.load_mock_connections
```

Open http://localhost:5173/demo, or open http://localhost:5173 and sign up with a made-up email. Any four answers finish the profile. Sample
people answer by themselves. To answer as the other person, set `$env:SAMPLE_PEOPLE_ANSWER = "false"`
before you start the backend, and use a login from `table.txt`, which step 3 creates.

**Tests:** run `npm test` in `frontend`. In `backend`, set `TEST_DATABASE_URL` to the database address
above and run `python -m pytest`.

## Status

Right.co is a working prototype. The search suggests only Sample people, who are clearly marked in the
app. So far our technical lead did all tests with the real AI: 34 interviews started and 23 finished,
for about AED 0.018 each. We will update these numbers after testing with real people.

Emails are not verified, and there is no password reset yet.
