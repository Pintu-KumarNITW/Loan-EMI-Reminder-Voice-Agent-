from contextlib import asynccontextmanager
from typing import Optional

from dotenv import load_dotenv
from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, Response
from pydantic import BaseModel, Field

from .db import init_db, save_call_event, create_reminder, list_reminders, get_stats
from .agent import classify_customer_intent, generate_reply

load_dotenv()

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield

app = FastAPI(
    title="Loan EMI Reminder Voice Agent",
    description="A conversational EMI reminder backend with LLM intent classification and call-event webhooks.",
    version="1.0.0",
    lifespan=lifespan,
)

class ReminderRequest(BaseModel):
    customer_name: str = Field(..., min_length=1, max_length=100)
    phone_number: str = Field(..., min_length=5, max_length=30)
    loan_id: str = Field(..., min_length=1, max_length=60)
    due_date: str
    emi_amount: float = Field(..., gt=0)
    notes: Optional[str] = None

class MessageRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    customer_name: Optional[str] = "Customer"

@app.get("/", response_class=HTMLResponse)
def home():
    return """
    <!doctype html><html><head><title>Loan EMI Reminder Voice Agent</title>
    <style>
      body{font-family:Arial,sans-serif;background:#101827;color:#e5e7eb;margin:0;padding:40px}
      main{max-width:850px;margin:auto} .card{background:#1f2937;padding:22px;border-radius:12px;margin:16px 0}
      code{color:#93c5fd} a{color:#93c5fd}
    </style></head><body><main>
    <h1>Loan EMI Reminder Voice Agent</h1>
    <p>FastAPI + Groq LLM + SQLite webhook backend</p>
    <div class="card"><h3>API documentation</h3><p>Explore and test endpoints at <a href="/docs">/docs</a>.</p></div>
    <div class="card"><h3>Available endpoints</h3>
    <p><code>POST /api/reminders</code> — create an EMI reminder</p>
    <p><code>GET /api/reminders</code> — list reminders</p>
    <p><code>POST /api/classify</code> — classify customer intent and draft a reply</p>
    <p><code>POST /webhook/voice</code> — Twilio-compatible voice webhook</p>
    <p><code>POST /webhook/call-event</code> — record call status events</p>
    <p><code>GET /health</code> — health check</p></div>
    </main></body></html>
    """

@app.get("/health")
def health():
    return {"status": "ok", "service": "loan-emi-reminder-voice-agent"}

@app.post("/api/reminders", status_code=201)
def add_reminder(payload: ReminderRequest):
    try:
        reminder_id = create_reminder(payload.model_dump())
        return {"id": reminder_id, "message": "Reminder created"}
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))

@app.get("/api/reminders")
def reminders():
    return {"reminders": list_reminders()}

@app.get("/api/stats")
def stats():
    return get_stats()

@app.post("/api/classify")
def classify(payload: MessageRequest):
    intent = classify_customer_intent(payload.message)
    reply = generate_reply(intent, payload.customer_name or "Customer")
    return {"intent": intent, "reply": reply}

@app.post("/webhook/call-event")
async def call_event(request: Request):
    """Accept common telephony webhook fields as JSON or form data."""
    content_type = request.headers.get("content-type", "")
    if "application/json" in content_type:
        data = await request.json()
    else:
        form = await request.form()
        data = dict(form)
    event_id = save_call_event(data)
    return {"received": True, "event_id": event_id}

@app.post("/webhook/voice")
async def voice_webhook(
    SpeechResult: Optional[str] = Form(default=None),
    From: Optional[str] = Form(default=None),
):
    """Twilio-style speech webhook that returns TwiML XML."""
    speech = (SpeechResult or "").strip()
    if not speech:
        greeting = "Hello. This is an automated loan EMI reminder assistant. Please tell me if you have paid your EMI, need more time, or have a question."
        body = f'<Response><Gather input="speech" action="/webhook/voice" method="POST" speechTimeout="auto"><Say>{greeting}</Say></Gather><Say>We did not receive a response. Goodbye.</Say></Response>'
        return Response(content=body, media_type="application/xml")

    intent = classify_customer_intent(speech)
    reply = generate_reply(intent, "Customer")
    safe_reply = reply.replace("&", "and").replace("<", "").replace(">", "")
    body = f'<Response><Say>{safe_reply}</Say><Hangup/></Response>'
    save_call_event({"From": From or "", "CallStatus": "speech_received", "SpeechResult": speech, "Intent": intent})
    return Response(content=body, media_type="application/xml")
