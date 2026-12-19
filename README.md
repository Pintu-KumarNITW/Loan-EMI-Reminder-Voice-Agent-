# Loan EMI Reminder Voice Agent

An AI-assisted voice-agent backend prototype that handles customer responses during loan EMI reminder calls. It classifies customer intent, generates a context-appropriate response, records call events, and stores reminder records.

**Tech stack:** Python · FastAPI · Groq LLM · Prompt Engineering · Webhooks · SQLite · Render

---

## Overview

The service exposes REST APIs and a speech webhook for a telephony provider. When a customer response is received, the agent classifies it into an intent and returns a suitable response. Groq-powered classification is used when an API key is configured; a local rule-based fallback keeps the project runnable without an external LLM key.

### Key capabilities

- **Intent classification:** identifies payment confirmation, pending payment, extension request, dispute, human-support request, and general queries.
- **LLM integration:** uses a structured prompt with Groq to return one of the supported intent labels.
- **Fallback handling:** uses keyword-based classification when Groq is not configured or unavailable.
- **Voice webhook:** accepts speech input and returns TwiML XML for a compatible telephony workflow.
- **Call-event logging:** accepts call status events and stores the payload in SQLite.
- **Reminder management:** creates and lists EMI reminder records through REST endpoints.
- **API documentation:** interactive Swagger UI is available through FastAPI.

## Architecture

```mermaid
flowchart TD
    A[Customer response] --> B[Telephony provider / webhook]
    B --> C[FastAPI application]
    C --> D[Intent classification]
    D --> E{Groq API configured?}
    E -->|Yes| F[Groq LLM prompt]
    E -->|No or unavailable| G[Rule-based fallback]
    F --> H[Intent label]
    G --> H
    H --> I[Response generation]
    I --> J[TwiML response]
    C --> K[SQLite database]
    B --> L[Call event webhook]
    L --> K
    C --> M[Reminder REST APIs]
    M --> K
```

## Supported customer intents

| Intent | Example customer response | Agent handling |
|---|---|---|
| `payment_done` | "I have already paid." | Acknowledges the payment report |
| `payment_pending` | "I will pay tomorrow." | Acknowledges the stated payment plan |
| `extension_request` | "I need a few more days." | Records the request and directs customer to lender support |
| `dispute` | "The amount is incorrect." | Directs customer to official support for verification |
| `human_support` | "I want to speak to an agent." | Directs customer to official support |
| `general_query` | "Can you explain this reminder?" | Provides a safe general response |

## Project structure

```text
Loan-EMI-Reminder-Voice-Agent/
├── app/
│   ├── __init__.py
│   ├── agent.py          # Groq prompt + rule-based intent fallback
│   ├── db.py             # SQLite persistence and queries
│   └── main.py           # FastAPI routes and webhooks
├── .env.example          # Environment variable template
├── .gitignore
├── Dockerfile
├── render.yaml           # Render Blueprint configuration
├── requirements.txt
└── README.md
```

## Getting started

### 1. Prerequisites

- Python 3.11+
- pip
- Optional: Groq API key for LLM-based intent classification

### 2. Clone the repository

```bash
git clone https://github.com/Pintu-KumarNITW/Loan-EMI-Reminder-Voice-Agent-.git
cd Loan-EMI-Reminder-Voice-Agent-
```

### 3. Create a virtual environment

**Windows PowerShell**

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**macOS / Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

### 5. Configure environment variables

Copy `.env.example` to a new file named `.env`:

```env
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=llama-3.3-70b-versatile
DATABASE_PATH=data/emi_agent.db
```

The Groq key is optional. Without it, the local fallback classifier is used. Never commit the real `.env` file or expose API keys in source control.

### 6. Run the application

```bash
uvicorn app.main:app --reload
```

The application runs locally at `http://127.0.0.1:8000`.

| Resource | URL |
|---|---|
| Home | http://127.0.0.1:8000/ |
| Swagger API docs | http://127.0.0.1:8000/docs |
| ReDoc | http://127.0.0.1:8000/redoc |
| Health check | http://127.0.0.1:8000/health |

## API reference

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Check application health |
| POST | `/api/reminders` | Create an EMI reminder |
| GET | `/api/reminders` | Retrieve saved reminders |
| GET | `/api/stats` | Retrieve reminder and call-event counts |
| POST | `/api/classify` | Classify a customer message and generate a reply |
| POST | `/webhook/voice` | Receive speech input and return TwiML |
| POST | `/webhook/call-event` | Store telephony call-event payloads |

### Example: classify a customer message

**Request** — `POST /api/classify`

```json
{
  "customer_name": "Aarav",
  "message": "I will pay my EMI tomorrow"
}
```

**Example response**

```json
{
  "intent": "payment_pending",
  "reply": "Thank you, Aarav. Please make the EMI payment by the committed date and use your lender's official payment channel. Goodbye."
}
```

### Example: create a reminder

**Request** — `POST /api/reminders`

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

### Webhook payloads

- `POST /webhook/call-event` accepts JSON or form-encoded call-event fields such as `CallSid`, `CallStatus`, `From`, `To`, and `Duration`. The received payload is stored in SQLite.
- `POST /webhook/voice` accepts a `SpeechResult` form field and returns TwiML XML. A compatible provider can be configured to call this endpoint after speech recognition.

## Deployment on Render

This repository includes a `render.yaml` Blueprint file.

1. Push the repository to GitHub.
2. In Render, choose **New → Blueprint** and connect this repository.
3. Set `GROQ_API_KEY` as a secret environment variable if LLM classification is required.
4. Deploy the service.
5. Verify the deployed `/health` and `/docs` endpoints.

The Blueprint configures a persistent disk for SQLite at `/var/data`. Confirm that the disk is provisioned on the Render plan you use.

## Design decisions

- **FastAPI** provides typed request validation and automatically generated API documentation.
- **Groq** provides LLM-based classification when credentials are available.
- **Rule-based fallback** makes local development and basic demonstrations possible without an LLM API key.
- **SQLite** keeps the prototype lightweight and easy to run locally.
- **Webhook endpoints** separate voice interactions and call-event ingestion from reminder-management APIs.

## Limitations and future improvements

This is a portfolio/demo backend, not a production banking or collections platform. It currently does not initiate outbound calls, verify loan balances or payments, approve payment extensions, or connect to a lender's core banking system.

Potential next steps:

- Add automated unit and integration tests.
- Add telephony-provider signature verification and webhook authentication.
- Add API authentication, authorization, rate limiting, and structured logging.
- Add consent, opt-out, retry, and audit workflows.
- Integrate an approved outbound calling provider and lender payment-verification APIs.
- Add stronger input validation for phone numbers and due dates.

## Security and responsible use

Use synthetic/demo data while testing. Obtain appropriate consent before contacting customers or processing call recordings/transcripts. Do not collect or store OTPs, PINs, passwords, CVVs, or full payment-card details. Keep API keys in environment variables and validate provider webhook signatures before production use.

---

**Author:** Pintu Kumar  
**Repository:** [Loan EMI Reminder Voice Agent](https://github.com/Pintu-KumarNITW/Loan-EMI-Reminder-Voice-Agent-)
