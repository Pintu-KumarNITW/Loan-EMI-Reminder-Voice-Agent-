# Loan EMI Reminder Voice Agent

A portfolio-ready backend prototype for a conversational loan EMI reminder agent. It uses **FastAPI**, optional **Groq LLM** intent classification, **SQLite** persistence, and webhook endpoints that can be connected to a telephony provider such as Twilio.

## Features

- Classifies customer responses into `payment_done`, `payment_pending`, `extension_request`, `dispute`, `human_support`, or `general_query`.
- Uses Groq when `GROQ_API_KEY` is configured.
- Falls back to a local keyword classifier when no API key is configured.
- Stores EMI reminders and incoming call events in SQLite.
- Exposes a Twilio-style speech webhook that returns TwiML.
- Includes API docs, health endpoint, Render configuration, and Dockerfile.

> **Important:** This is a demonstration project, not a production banking system. It does not initiate outbound calls, access lender accounts, verify payments, or approve extensions. Use authorized customer data only, obtain consent, and connect only to official lender/telephony systems. Never collect OTPs, PINs, passwords, or full card details.

## Project structure

```text
loan-emi-reminder-voice-agent/
├── app/
│   ├── __init__.py
│   ├── agent.py
│   ├── db.py
│   └── main.py
├── data/                  # created automatically; SQLite database
├── .env.example
├── .gitignore
├── Dockerfile
├── render.yaml
├── requirements.txt
└── README.md
```

## Run locally (Windows)

1. Install Python 3.11 or newer.
2. Open this folder in VS Code and open a terminal.
3. Create and activate a virtual environment:

   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

4. Install dependencies:

   ```powershell
   pip install -r requirements.txt
   ```

5. Copy `.env.example` to `.env`. Add your Groq key to `GROQ_API_KEY` if you want LLM classification. The app also works without it.

6. Start the API:

   ```powershell
   uvicorn app.main:app --reload
   ```

7. Open:
   - App home: http://127.0.0.1:8000/
   - Swagger API docs: http://127.0.0.1:8000/docs
   - Health: http://127.0.0.1:8000/health

## API examples

### Create an EMI reminder

`POST /api/reminders`

```json
{
  "customer_name": "Aarav",
  "phone_number": "+919876543210",
  "loan_id": "LN-1001",
  "due_date": "2026-12-25",
  "emi_amount": 8500,
  "notes": "Demo record"
}
```

### Classify a customer response

`POST /api/classify`

```json
{
  "customer_name": "Aarav",
  "message": "I will pay my EMI tomorrow"
}
```

Example response:

```json
{
  "intent": "payment_pending",
  "reply": "Thank you, Aarav. Please make the EMI payment by the committed date and use your lender's official payment channel. Goodbye."
}
```

### List reminders

`GET /api/reminders`

### Call event webhook

`POST /webhook/call-event`

Accepts JSON or form-encoded telephony event fields such as `CallSid`, `CallStatus`, `From`, `To`, and `Duration`. The complete payload is stored in SQLite.

### Voice webhook

`POST /webhook/voice`

The endpoint accepts a `SpeechResult` form field and responds with TwiML XML. For a telephony integration, expose the deployed HTTPS URL and configure it in the provider's voice webhook settings. Provider-specific signature validation should be added before production use.

## Groq setup

Create a Groq API key in your Groq account, then put it in `.env`:

```env
GROQ_API_KEY=your_key_here
GROQ_MODEL=llama-3.3-70b-versatile
```

Do not commit `.env` or expose API keys in GitHub.

## Deploy on Render

1. Push this project to a GitHub repository.
2. In Render, create a new **Blueprint** and select the repository containing `render.yaml`.
3. Add `GROQ_API_KEY` as a secret environment variable (optional).
4. Deploy. The service starts with `uvicorn app.main:app`.
5. Test `/health` and `/docs` on the deployed URL.

The Render blueprint configures a persistent disk at `/var/data` for SQLite. If you deploy without a persistent disk, local database files may be lost when the service restarts or redeploys.

## Suggested next improvements

- Add automated tests and input validation for date/phone formats.
- Verify telephony webhook signatures.
- Add authentication and role-based access to reminder APIs.
- Add consent, opt-out, retry, and audit workflows.
- Integrate a real telephony provider's outbound-call API and call recording/transcription only with appropriate consent.
- Add lender-specific payment verification through approved APIs.
