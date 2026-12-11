"""WorkSmart AI backend: voice transcript / camera image -> structured tasks, notes, flashcards."""
import os
from pathlib import Path
from typing import List, Literal, Optional

from dotenv import load_dotenv
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from google import genai
from google.genai import types
from pydantic import BaseModel

load_dotenv()
MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
MAX_IMAGE_BYTES = 8 * 1024 * 1024


class TaskItem(BaseModel):
    title: str
    due_date: Optional[str] = None
    priority: Literal["High", "Medium", "Low"] = "Medium"
    category: Literal["Task", "Study", "Reminder", "Meeting"] = "Task"


class Flashcard(BaseModel):
    question: str
    answer: str


class AgentResponse(BaseModel):
    summary: str
    extracted_text: str
    tasks: List[TaskItem]
    flashcards: List[Flashcard]


class VoiceRequest(BaseModel):
    transcript: str
    current_datetime: Optional[str] = None


SYSTEM = """You are WorkSmart AI, a mobile productivity agent.
Analyze the user's voice transcript or camera image (whiteboard, handwritten notes, poster, or document).
1. Summarize the core message in 1-2 crisp sentences.
2. Extract every actionable task, deadline, and priority level.
3. If the input contains educational or technical concepts, generate 2-4 concise study flashcards.
Put the cleaned transcript or the text read from the image in extracted_text.
Write each task title as a short imperative phrase. Return strictly valid JSON matching the schema."""

MODE_HINT = {
    "tasks": "Focus on actionable tasks and return no flashcards.",
    "study": "Focus on study notes: always generate 3-5 flashcards.",
    "auto": "Decide what is most useful for the person.",
}

app = FastAPI(title="WorkSmart AI")
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("ALLOWED_ORIGINS", "*").split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)


def run_agent(parts: list, now: Optional[str], mode: str = "auto") -> AgentResponse:
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        raise HTTPException(500, "GEMINI_API_KEY is not set on the server.")
    instruction = (
        f"{SYSTEM}\n{MODE_HINT[mode]}\nCurrent date/time: {now or 'unknown'}. "
        "Resolve words like 'tonight' or 'tomorrow' against it. "
        "Write due_date as 'YYYY-MM-DD HH:MM' (24h, the user's local time) or null."
    )
    try:
        resp = genai.Client(api_key=key).models.generate_content(
            model=MODEL,
            contents=parts,
            config=types.GenerateContentConfig(
                system_instruction=instruction,
                response_mime_type="application/json",
                response_schema=AgentResponse,
                temperature=0.2,
            ),
        )
        return AgentResponse.model_validate_json(resp.text)
    except Exception as exc:  # surface a readable message to the phone UI
        raise HTTPException(502, f"AI processing failed: {exc}")


@app.get("/api/health")
def health():
    return {"ok": True, "model": MODEL}


@app.post("/api/process-voice", response_model=AgentResponse)
def process_voice(req: VoiceRequest):
    if not req.transcript.strip():
        raise HTTPException(400, "Transcript is empty.")
    return run_agent([f"Voice transcript:\n{req.transcript}"], req.current_datetime)


@app.post("/api/process-image", response_model=AgentResponse)
async def process_image(
    file: UploadFile = File(...),
    mode: str = Form("auto"),
    current_datetime: Optional[str] = Form(None),
):
    if mode not in MODE_HINT:
        raise HTTPException(400, "mode must be tasks, study or auto.")
    if file.content_type not in ("image/jpeg", "image/png"):
        raise HTTPException(400, "Upload a JPEG or PNG image.")
    data = await file.read()
    if len(data) > MAX_IMAGE_BYTES:
        raise HTTPException(413, "Image is too large (max 8 MB).")
    part = types.Part.from_bytes(data=data, mime_type=file.content_type)
    return run_agent([part, "Read this image and process it."], current_datetime, mode)


# Serve the PWA from the same origin so one HTTPS deploy is enough.
FRONTEND = Path(__file__).resolve().parent.parent / "frontend"
if FRONTEND.exists():
    app.mount("/", StaticFiles(directory=FRONTEND, html=True), name="web")
