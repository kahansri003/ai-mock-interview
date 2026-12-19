# AI Mock Interview Platform (Voice)

Answer interview questions by speaking. The app transcribes your voice, scores
**content, clarity and confidence**, saves every attempt in SQL, and shows your
improvement over time on a React dashboard.

**Stack:** React (Vite) + Recharts · FastAPI (Python) · MySQL or SQLite · Claude API (optional)

```
Browser (React)
  mic -> Web Speech API -> transcript + seconds
        |
        v  POST /sessions/{id}/answers
FastAPI -> scoring.py (speech metrics + Claude) -> SQL (answers table)
        |
        v  GET /stats
React dashboard (line chart + history)
```

---------------------------------------------------------------------------
## PART 1 - Run it first (15 minutes)

You need: Python 3.10+, Node.js 18+, Chrome or Edge (Firefox has no speech recognition).

### Backend
```bash
cd backend
python -m venv .venv
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
# Windows Command Prompt: .venv\Scripts\activate.bat
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env      # Windows Command Prompt
# Windows PowerShell: Copy-Item .env.example .env
# macOS/Linux: cp .env.example .env
uvicorn app.main:app --reload
```
If PowerShell blocks `Activate.ps1`, use Command Prompt activation or run
`Set-ExecutionPolicy -Scope Process Bypass`, then activate in the current
PowerShell session.

Open http://localhost:8000/docs - you should see the API. Questions are seeded automatically.

### Frontend (new terminal)
```bash
cd frontend
npm install
npm run dev
```
If Windows PowerShell blocks `npm.ps1`, use `npm.cmd` instead (for example,
`npm.cmd install` and `npm.cmd run dev`), or use Command Prompt.

Open http://localhost:5173, create an account, pick a role, press **Record**, and speak.

### Use MySQL instead of SQLite
1. Create the database: run `backend/schema.sql` in phpMyAdmin / MySQL Workbench (or just `CREATE DATABASE mock_interview;`).
2. In `backend/.env` set:
   `DATABASE_URL=mysql+pymysql://root:YOURPASSWORD@localhost:3306/mock_interview`
3. Restart uvicorn. Tables are created automatically.

### Turn on real AI scoring (optional)
Put your key in `backend/.env`: `ANTHROPIC_API_KEY=sk-ant-...`
Without a key the app still works using a rule-based scorer, so you can build and demo for free.

---------------------------------------------------------------------------
## PART 2 - Build it yourself, step by step

Type the code yourself instead of copying. Each step ends with a check so you know it works.

### Step 1 - Plan the database (30 min)
Four tables: `users`, `questions`, `interview_sessions` (one interview round), `answers` (one scored answer).
Relationship: user 1-N sessions 1-N answers; each answer points to one question.
Draw this on paper first. Interviewers love asking "explain your database design".
*Check:* you can explain why `answers` stores `session_id` and not `user_id`.

### Step 2 - Backend setup (`backend/app/database.py`, `models.py`)
- `database.py` creates the SQLAlchemy engine from `DATABASE_URL`.
- `models.py` defines the four tables as Python classes (this is an ORM: classes instead of raw SQL).
*Check:* run `python -c "from app.main import app"` and see `interview.db` appear.

### Step 3 - Authentication (`auth.py`)
- Passwords are **hashed** with PBKDF2 + salt, never stored as plain text.
- Login returns a **JWT token**. The React app sends it in the `Authorization: Bearer` header.
- `current_user` is a dependency that protects any route you add it to.
*Check:* in `/docs`, register, then call `/me` with the token.

### Step 4 - Seed questions (`seed.py`)
Each question has a `keywords` column. The fallback scorer uses it to check if you mentioned key terms.
*Task:* add 5 questions for a new role such as "Data Analyst".

### Step 5 - The scoring engine (`scoring.py`) - the heart of the project
| Score | How it is calculated |
|---|---|
| Content | Claude judges correctness (or keyword match without an API key) |
| Clarity | Claude + rules: sentence length, answer length, structure words ("first", "because") |
| Confidence | Pace (110-160 words/min is ideal), filler words (um, like), hedging (I think, maybe), answer length |
| Overall | 45% content + 30% clarity + 25% confidence |

Key idea: **wpm = word count / minutes spoken**. The browser measures the seconds; Python does the maths.
*Check:* in a Python shell call `speech_metrics("um I think it is like a list", 10)`.

### Step 6 - API routes (`main.py`)
1. `POST /sessions` - pick random questions for a role, create a session.
2. `POST /sessions/{id}/answers` - score one answer and save it.
3. `POST /sessions/{id}/finish` - return averages for the round.
4. `GET /stats` - one data point per session for the chart.
Always check `session.user_id == user.id` so users can't read each other's data.
*Check:* run the whole flow in `/docs`.

### Step 7 - React project and API helper
`npm create vite@latest frontend -- --template react`, then `npm i recharts`.
Put every `fetch` call in `src/api.js` so components stay clean.

### Step 8 - Voice input (`hooks/useSpeech.js`)
- `SpeechRecognition` (browser, free) turns speech into text. `continuous = true` keeps listening; `interimResults = true` shows words live.
- `speechSynthesis` reads the question aloud.
- We store `Date.now()` when recording starts to get `duration_sec`.
*Check:* a tiny test page that logs what you say.

### Step 9 - Interview page (`pages/Interview.jsx`)
State machine: **setup -> question -> result -> next question -> summary**.
The transcript is shown in a textarea so users can fix recognition mistakes (accents cause errors; this makes the app fair).

### Step 10 - Dashboard (`pages/Dashboard.jsx`)
Recharts `LineChart` with one line each for overall, content, clarity, confidence. Below it, a history table where you can open past answers and see feedback.

### Step 11 - Polish and test
- Test with: a long good answer, a very short answer, an answer full of "um".
- Handle errors: mic blocked, backend offline, empty answer.
- Add loading states (already in the code - find them).

### Step 12 - Deploy and publish
- Backend: Render or Railway (set `DATABASE_URL`, `SECRET_KEY`, `ANTHROPIC_API_KEY`). Update `allow_origins` in `main.py` to your frontend URL.
- Frontend: Vercel/Netlify with env var `VITE_API_URL=https://your-backend-url`.
- Push to GitHub with screenshots and a short demo video in the README.

---------------------------------------------------------------------------
## PART 3 - Interview talking points

- "Confidence is estimated from speech pace, filler words and hedging in the transcript. It does not analyse tone of voice." (Saying this honestly impresses interviewers.)
- "If the AI call fails, the app falls back to a rule-based scorer, so the interview never crashes."
- "Passwords are hashed with salt, routes are protected with JWT, and every query is scoped to the logged-in user."
- "Speech recognition runs in the browser, so there is no audio upload and no storage cost or privacy risk."

## PART 4 - Upgrade ideas
1. Resume-based questions: upload a resume and have the AI generate questions from it.
2. Follow-up questions: Claude asks a second question based on the previous answer.
3. Real audio analysis: record audio with `MediaRecorder` and analyse pauses/volume with `librosa`.
4. Weak-topic report: `GROUP BY` question category to show weakest areas.
5. Streaks, daily goals and a leaderboard.
6. Docker Compose for MySQL + backend + frontend.

## Troubleshooting
| Problem | Fix |
|---|---|
| "Microphone blocked" | Click the lock icon in the address bar and allow the mic |
| No speech recognition | Use Chrome or Edge; needs internet because Chrome sends audio to Google's service |
| "Speech service network error" | Check internet/VPN/proxy and Chrome's speech-recognition availability; the app can still be used by typing in "Your answer" |
| CORS error | Backend must be running; frontend URL must match `allow_origins` in `main.py` |
| MySQL "Access denied" | Check user/password in `DATABASE_URL`; the DB must exist |
| Scores look odd | Check the transcript textarea - bad recognition lowers scores |
| Backend dependency/build error on Python 3.14 | Update to the latest packages from `requirements.txt`; the project no longer uses the older Pydantic 2.9.x stack that requires native compilation |
| PowerShell refuses to run scripts | Activate in Command Prompt, or use `Set-ExecutionPolicy -Scope Process Bypass` for the current session |
| PowerShell blocks `npm.ps1` | Run `npm.cmd` or use Command Prompt |
| Chrome/Edge Web Speech shows `network` | Check internet/VPN/proxy, or type the answer manually. The project uses browser speech recognition and does not require a cloud transcription key |
