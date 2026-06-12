# High-Level Design: Pi Interview Agent

## Purpose

This document describes the end-to-end technical flow for the local-first interview update agent. The system receives a text update, uses a local Gemma GGUF model through `llama-cpp-python` to classify and extract interview details, routes the result through an agent workflow, and updates an interview tracker sheet through a tool call.

The recommended Raspberry Pi deployment avoids storing Google service account credentials locally by calling a Google Apps Script Web App, which updates the Google Sheet on behalf of the sheet owner.

## Architecture Overview

```text
Mobile app / curl / client
        |
        | POST /agent/command
        | Authorization: Bearer <API_TOKEN>
        v
FastAPI app
        |
        | validates request and bearer token
        v
LangGraph agent workflow
        |
        | classify conversation
        | extract interview fields
        v
Local Gemma GGUF model
llama-cpp-python
        |
        | JSON extraction result
        v
Agent decision logic
        |
        | ignored / needs clarification / update sheet
        v
Tool registry
        |
        | selected tool
        v
Sheet update tool
        |
        | Option A: mock local update
        | Option B: Google Sheets API using service account
        | Option C: Apps Script webhook workaround
        v
Google Apps Script Web App
        |
        | append or update row
        v
Google Sheet: Interview Tracker
        |
        | result JSON
        v
FastAPI response to client
```

WiZ bulb control is a separate internal workflow selected behind the same public `/agent/command` endpoint:

```text
Mobile app / curl / client
        |
        | POST /agent/command
        | Authorization: Bearer <API_TOKEN>
        v
FastAPI app
        |
        | validates request and bearer token
        v
WiZ LangGraph workflow
        |
        | classify light intent
        | resolve room from config/wiz_bulbs.yaml
        v
WiZ local UDP tool
        |
        | setPilot command on UDP port 38899
        v
Philips WiZ bulb on local Wi-Fi
```

## Main Components

### Client

The client can be a mobile no-code app, a local script, or `curl`. It sends transcribed voice text or typed text to the FastAPI API.

Endpoint:

```text
POST /agent/command
```

Example request body:

```json
{
  "text": "HR from Acme said my round 3 is completed and next round is scheduled next Monday",
  "source": "mobile_app",
  "timezone": "Asia/Kolkata"
}
```

Authentication is handled by a simple bearer token:

```text
Authorization: Bearer <API_TOKEN>
```

### FastAPI Application

FastAPI exposes the HTTP surface for the system.

Key responsibilities:

- expose `/health`
- expose `/agent/command`
- validate request payloads
- enforce bearer-token authentication
- initialize the agent graph
- return the final structured response

Relevant files:

```text
app/main.py
app/schemas.py
app/services/auth.py
app/config.py
```

### Configuration

Runtime behavior is controlled through `.env`.

Important settings:

```env
MODEL_MODE=local
SHEETS_MODE=mock
LOCAL_MODEL_PATH=models/gemma-3-1b-it-Q4_K_M.gguf
API_TOKEN=change-me
```

For Apps Script mode, the project can use a webhook URL instead of a Google service account:

```env
SHEETS_MODE=appscript
APPS_SCRIPT_WEBHOOK_URL=https://script.google.com/macros/s/...
APPS_SCRIPT_TOKEN=your-apps-script-secret
```

The codebase supports `mock`, `google`, and `appscript` sheet modes.

### Local Gemma Model

The local model is a GGUF file loaded through `llama-cpp-python`.

Example:

```text
models/gemma-3-1b-it-Q4_K_M.gguf
```

The model is responsible for returning structured JSON for:

- conversation classification
- interview field extraction

Relevant files:

```text
app/llm/llama_cpp_llm.py
app/llm/mock_llm.py
app/agent/prompts.py
app/agent/extraction.py
```

Important behavior:

- `MODEL_MODE=mock` uses deterministic local mock extraction.
- `MODEL_MODE=local` loads the GGUF model from `LOCAL_MODEL_PATH`.
- The local model output is parsed and normalized before being converted into the app schema.

### Agent Workflow

The agent workflow is implemented with LangGraph.

Relevant file:

```text
app/agent/graph.py
```

Flow:

```text
receive_input
    |
classify_conversation
    |
extract_interview_fields
    |
decide_action
    |
select_tool
    |
execute_tool
    |
finalize_response
```

Node responsibilities:

```text
receive_input
Trim and prepare the incoming user text.

classify_conversation
Ask the LLM whether the text is an interview update or something else.

extract_interview_fields
Ask the LLM to extract company, role, round, status, next round date, HR contact, notes, and confidence.

decide_action
Decide whether to ignore, ask for clarification, or update the tracker.

select_tool
Choose the sheet update tool based on configuration.

execute_tool
Run the selected tool.

finalize_response
Build the response returned to the client.
```

### Tool Registry

Tools are loaded through a manifest-backed registry.

Relevant files:

```text
app/tools/manifest.yaml
app/tools/registry.py
app/tools/base.py
app/tools/mock_sheets_tool.py
app/tools/google_sheets_tool.py
app/tools/appscript_sheets_tool.py
```

Tool modes:

```text
mock
Writes to an in-memory mock sheet. Best for local tests.

google
Writes directly to Google Sheets using a service account JSON.

appscript
Sends extracted interview data to a Google Apps Script Web App URL.

wiz
Controls Philips WiZ bulbs locally over Wi-Fi using room/IP config.
```

## Apps Script Workaround

The Apps Script workaround avoids keeping Google service account credentials on the Raspberry Pi.

Flow:

```text
FastAPI tool call
        |
        | HTTPS POST with secret token and extracted fields
        v
Google Apps Script Web App
        |
        | executes as sheet owner
        v
Google Sheet
```

Why this helps:

- no service account JSON on the Raspberry Pi
- no Google Sheets API client setup in Python
- the Apps Script runs with the Google account permissions of the script owner
- the Pi only needs internet access and the webhook URL

Security model:

- keep the Apps Script URL private
- include an `APPS_SCRIPT_TOKEN` in each request
- Apps Script rejects requests with a missing or invalid token
- avoid relying only on "anyone can edit" sheet sharing

Example tool payload:

```json
{
  "token": "your-apps-script-secret",
  "company": "Acme",
  "role": "Backend Engineer",
  "description": null,
  "experience_required": "4-8 years",
  "status": "Completed",
  "current_round": "Round 3",
  "last_round_status": null,
  "next_round": "Round 4",
  "next_round_date": "2026-06-15",
  "date_of_interview": "2026-06-15 16:30",
  "expected_shared": null,
  "offered": null,
  "action_pending": "Follow up with HR",
  "hr_contact": null,
  "notes": "HR said the next round is Monday",
  "source_text": "HR from Acme said my round 3 is completed and next round is scheduled next Monday"
}
```

Example Apps Script response:

```json
{
  "ok": true,
  "action": "updated",
  "row": 5
}
```

## End-to-End Request Flow

### 1. Client Sends Request

The client sends a POST request to FastAPI with bearer-token authentication.

```text
POST http://<pi-host>:8000/agent/command
Authorization: Bearer <API_TOKEN>
Content-Type: application/json
```

### 2. FastAPI Authenticates Request

`require_bearer_token` validates the `Authorization` header against `API_TOKEN`.

Invalid token result:

```text
403 Invalid bearer token
```

Missing token result:

```text
401 Missing bearer token
```

### 3. FastAPI Builds Initial Agent State

The API creates an initial state object containing:

```text
input_text
source
timezone
category
extracted
selected_tool
tool_result
action
confidence
errors
final_response
```

### 4. Agent Classifies the Text

The agent sends the user text to the selected LLM.

Expected classification output:

```json
{
  "category": "interview",
  "confidence": 0.8
}
```

### 5. Agent Extracts Interview Fields

If the category is `interview`, the agent asks the LLM for detailed extraction.

Expected extraction output:

```json
{
  "category": "interview",
  "company": "Acme",
  "role": "Backend Engineer",
  "description": null,
  "experience_required": null,
  "status": "completed",
  "current_round": "Round 3",
  "last_round_status": null,
  "next_round": null,
  "next_round_date": null,
  "date_of_interview": null,
  "expected_shared": null,
  "offered": null,
  "action_pending": null,
  "hr_contact": null,
  "notes": "Next round is scheduled next Monday",
  "confidence": 0.8,
  "needs_clarification": []
}
```

### 6. Agent Decides Action

The agent decides one of:

```text
ignored
needs_clarification
updated
```

If the message is not an interview update, it is ignored.

If a company is missing and partial updates are disabled, the agent asks for clarification.

Otherwise, the update proceeds to tool execution.

### 7. Agent Selects Tool

Tool selection is based on sheet mode.

```text
SHEETS_MODE=mock
Use mock_sheets_interview_tracker.

SHEETS_MODE=google
Use google_sheets_interview_tracker.

SHEETS_MODE=appscript
Use appscript_sheets_interview_tracker.
```

### 8. Tool Updates Tracker

For Apps Script mode, the Python tool sends an HTTPS POST to the Apps Script Web App.

The Apps Script:

- validates token
- opens the target worksheet
- finds an existing row by company name
- updates the row if found
- appends a new row if not found
- returns JSON result

### 9. Agent Finalizes Response

The final response includes:

```text
category
action
company
extracted
sheet_result
confidence
message
```

Example response:

```json
{
  "category": "interview",
  "action": "updated",
  "company": "Acme",
  "extracted": {
    "company": "Acme",
    "current_round": "Round 3",
    "status": "completed"
  },
  "sheet_result": {
    "ok": true,
    "action": "updated",
    "row": 5
  },
  "confidence": 0.8,
  "message": "Updated interview tracker row for Acme."
}
```

## Deployment View

### Windows Development

```text
Developer machine
    |
    | runs FastAPI with reload
    v
Local Python venv
    |
    | loads GGUF from models/
    v
Local mock sheet or Apps Script webhook
    |
    v
Optional WiZ local status light
```

### Raspberry Pi Deployment

```text
Mobile app
    |
    | LAN or internet request
    v
Raspberry Pi
    |
    | FastAPI + LangGraph + llama-cpp-python
    v
Local Gemma GGUF model
    |
    | extracted structured payload
    v
Apps Script webhook
    |
    v
Google Sheet
    |
    v
Optional WiZ local status light
```

## Recommended Runtime Modes

### Local Development

```env
MODEL_MODE=mock
SHEETS_MODE=mock
```

Use this to validate API behavior and tests quickly.

### Local Model Testing

```env
MODEL_MODE=local
SHEETS_MODE=mock
LOCAL_MODEL_PATH=models/gemma-3-1b-it-Q4_K_M.gguf
```

Use this to validate Gemma extraction without touching a real sheet.

### Raspberry Pi With Apps Script

```env
MODEL_MODE=local
SHEETS_MODE=appscript
LOCAL_MODEL_PATH=models/gemma-3-1b-it-Q4_K_M.gguf
APPS_SCRIPT_WEBHOOK_URL=https://script.google.com/macros/s/...
APPS_SCRIPT_TOKEN=your-apps-script-secret
```

Use this to update Google Sheets without service account credentials on the Pi.

## Failure Handling

Common failure cases:

```text
Missing or invalid API token
FastAPI returns 401 or 403.

Model file missing
Local LLM initialization fails.

Model returns malformed JSON
Parser attempts to extract the first JSON object. If no valid object exists, request fails.

Missing company
Agent returns needs_clarification unless partial updates are enabled.

Apps Script token invalid
Apps Script returns unauthorized response.

Apps Script unavailable
Tool returns an error result and the API response should reflect the failed sheet update.
```

## Notes

The local model used by this project is Gemma, not Gemini. Gemini is Google's hosted/cloud model family, while Gemma is the local open-weight model family that can be run from a GGUF file through `llama-cpp-python`.

Keeping the GGUF file under `models/` is recommended for Raspberry Pi deployment because startup is more predictable and the app does not need to download model files at runtime.

