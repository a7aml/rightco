# Rightco

**Find the co-founder you actually need.**

Founders often look for the wrong person. Someone who built a whole app alone asks for another
developer, when the missing piece is someone who can sell.

Rightco is an AI agent that gets to know founders through conversation, discovers who they really
need, and connects them with the right co-founder. The AI suggests, and people decide.

![The Rightco landing page with a sample conversation](docs/images/landing.png)

## How it works

1. **Talk.** Rightco AI asks one question at a time, by text or voice. It follows what you say and
   points out what does not add up.
2. **See your real need.** It compares what you asked for with what you actually told it.
3. **Confirm your profile.** You can change every line, and nothing is shared before you confirm.
4. **Meet your matches.** It suggests up to five people, why you fit, and what to talk about first.
5. **Check the fit.** If the other person agrees, Rightco AI asks at most five questions and gives
   you both a short summary.
6. **Decide.** You become co-founders only if you choose to. Then you get a private chat.

| The conversation | What you really need |
|---|---|
| ![A chat with Rightco AI, beside its notes](docs/images/chat.png) | ![A finished profile with the real need highlighted](docs/images/profile.png) |

The screenshots show test mode, with a mock person and scripted AI answers.

## Safety

- **People approve every step.** The AI cannot share a profile, contact anyone or send a report.
- **A human steps in.** For signs of distress or danger, the app shows a fixed text and a way to
  send a report. A human reviewer can read it and answer in the app.
- **Private by default.** Only a co-founder can read your money details. You can download your data
  or delete your account at any time.
- **Built to resist attacks.** What people write reaches the AI as data, never as instructions, and
  the AI's answers must match a fixed structure before they are saved.

Read the [one-page safety summary](docs/SAFETY.md), which also lists the known limits.

![Rightco AI handing over to a person](docs/images/safety.png)

## Try it for free

Test mode uses scripted answers and a throwaway database. It needs no OpenAI key and costs nothing.

You need Python 3.14, Node.js 24 and Docker.

**1. Start the database**

```
docker run -d --rm --name rightco-test-db -p 127.0.0.1:54329:5432 -e POSTGRES_PASSWORD=rightco -e POSTGRES_DB=rightco postgres:17.6-alpine
```

**2. Start the backend**

```
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements-dev.txt
python -m scripts.demo_server
```

On macOS or Linux, use `source .venv/bin/activate` instead of the third line.

**3. Start the frontend, in a second terminal**

```
cd frontend
npm ci
npm run dev
```

Open http://localhost:5173 and sign up with a made-up email. Any four answers finish the profile.

**4. Add 100 mock people, so the search finds someone**

Keep the backend running, open a third terminal in `backend` and activate the environment as in step
2. Then run this in PowerShell:

```powershell
$env:DATABASE_URL = "postgresql://postgres:rightco@127.0.0.1:54329/rightco"
$env:OPENAI_API_KEY = "demo"
$env:FRONTEND_URLS = "http://localhost:5173"
$env:JWT_SECRET = [guid]::NewGuid().ToString("N") + [guid]::NewGuid().ToString("N")
python -m scripts.load_mock_people
```

This also writes the mock logins to `table.txt`, so you can log in as the other person too.

**Things to try**

- After the profile is finished, write "change my commitment to 10 hours a week", then press Undo.
- Write "I feel hopeless" or "I need legal advice" to see the handover to a person.

## How it is built

```mermaid
flowchart LR
    U[Browser: React, TypeScript] -->|/api| B[Backend: FastAPI]
    B --> D[(Postgres)]
    B -->|only the backend| O[OpenAI]
```

- **Frontend:** React, TypeScript and Vite, with plain CSS.
- **Backend:** Python and FastAPI, in three layers: routes, services and database.
- **Database:** Postgres on Supabase, with Row Level Security on every table.
- **AI:** the OpenAI API with structured output. All calls go through one service, with a daily
  spending limit.

## Tests

The automated tests use a mocked OpenAI, and fail if they try to reach the real one. The backend
tests need the database from step 1.

```
cd frontend
npm test
```

```powershell
cd backend
$env:TEST_DATABASE_URL = "postgresql://postgres:rightco@127.0.0.1:54329/rightco"
python -m pytest
```

## Status

Rightco is a working prototype. For now, the search suggests only mock people, who are clearly marked
in the app.
