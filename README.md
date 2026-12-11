# WorkSmart AI: Mobile Voice & Camera Task Agent

Team Code tech · iQOO Builders Cup (Productivity)

Speak or snap a photo. Get structured tasks, notes and flashcards.

```
worksmart-ai/
├── backend/    FastAPI + Gemini (/api/process-voice, /api/process-image, /api/health)
└── frontend/   Mobile PWA (index.html, manifest.json, sw.js, icon.svg)
```

## Run locally

```bash
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                # then paste your GEMINI_API_KEY
uvicorn main:app --reload
```

Open http://localhost:8000. The backend serves the frontend, so one process runs everything.
Interactive API docs are at http://localhost:8000/docs.

Quick API test:

```bash
curl -X POST localhost:8000/api/process-voice -H "Content-Type: application/json" \
  -d '{"transcript":"Push the FastAPI code tonight by 10 PM and prepare slides tomorrow morning","current_datetime":"2026-12-18T14:30:00+05:30"}'
```

## Test on your phone

Mic and camera only work on HTTPS (or localhost), so deploy first (below) or tunnel your laptop
(`ngrok http 8000`) and open the https link on the phone. Voice capture uses the Web Speech API
(Chrome on Android). Other browsers get the typed-input fallback.

## Deploy (Render, one service)

1. Push this folder to GitHub.
2. Render → New Web Service → root directory `backend`.
3. Build command: `pip install -r requirements.txt`
4. Start command: `uvicorn main:app --host 0.0.0.0 --port $PORT`
5. Add the env var `GEMINI_API_KEY`.
6. Open the Render URL on an Android phone and use "Add to Home screen".

Splitting the frontend onto Vercel/GitHub Pages: set `window.API_BASE` at the top of the script in
`frontend/index.html` to the backend URL, and set `ALLOWED_ORIGINS` on the backend to the frontend URL.

## What is built vs. the PRD

| Requirement | Status |
| :--- | :--- |
| US-01 / FR-03 voice → separate tasks with deadlines | Done (Web Speech API + Gemini) |
| US-02 / FR-04 camera → text, summary, tasks | Done (rear camera, client resize to 1280px, preview before sending) |
| US-03 category + priority tags | Done |
| US-04 / FR-05 flashcards | Done (swipe, tap to flip; "Study flashcards" mode for photos) |
| US-05 offline queue | Done (captures stored in localStorage, sent on reconnect) |
| FR-06 feed filters | Done (All / Tasks / Notes / Flashcards) |
| FR-07 edit, complete, export | Done (edit title and date, checkbox, `.ics` export, share sheet) |
| Dark mode, 360–430px layout | Done |
| SQLite storage | Skipped. Data lives in browser localStorage for the prototype. |

## Before the demo

- Test with noisy voice and angled whiteboard photos (Day 4 in the manual).
- Check latency on mobile data. The 4-second target depends on the Gemini model you pick (`GEMINI_MODEL`).
- Keep `GEMINI_API_KEY` only in server environment variables.
