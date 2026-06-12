# Pi Interview Agent

Local-first interview/application tracking agent for Windows development and Raspberry Pi deployment.

The app exposes one FastAPI command endpoint that accepts transcribed text, routes it to the right workflow, extracts job/interview fields with either a mock LLM or a local Gemma GGUF model, updates a tracker through mock storage, Google Sheets API, or a Google Apps Script webhook, and optionally controls Philips WiZ bulbs locally over Wi-Fi.

## Features

- Single FastAPI command API with bearer-token protection.
- Automatic routing between interview tracking and WiZ light-control workflows.
- LangGraph workflow for classification, extraction, tool selection, sheet update, and final response.
- Mock mode for fast local testing with no model or Google setup.
- Optional local Gemma GGUF support through `llama-cpp-python`.
- Google Apps Script mode for updating a sheet without storing Google service-account JSON on the Raspberry Pi.
- Google Sheets API mode for direct service-account based updates.
- Philips WiZ local Wi-Fi control for natural language light commands.
- Optional WiZ status light feedback for sheet update success, error, or clarification.
- One-line completed-request trace log for debugging agent node and tool flow.

## Sheet Template

The included Apps Script targets a job applicant tracker where row 4 is the header row, data starts at row 5, and the table starts at column B.

The template columns are:

```text
APP.
ID
POSITION TITLE
POSITION TITLE
DESCRIPTION
EXPERIENCE REQUIRED
HR Contact
Status
Round Completed
Last Update Made
DATE OF INTERVIEW
Expected Shared (Fix)
Offered (Fix)
Action Pending
NOTES
```

The first `POSITION TITLE` column is treated as role/job title. The second `POSITION TITLE` column is treated as company/employer. New rows get an incremental `APP.ID`; missing extracted fields are written as empty cells.

## Setup

### Windows

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload
```

Open:

```text
http://localhost:8000/health
```

### Raspberry Pi

```bash
sudo apt update
sudo apt install -y python3.11 python3.11-venv python3-pip build-essential cmake
python3.11 -m venv venv
source venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

For long-running deployment, run Uvicorn under `systemd`, `tmux`, or another process supervisor.

## Configuration

Create `.env` from `.env.example`.

```env
APP_ENV=dev
MODEL_MODE=mock
SHEETS_MODE=mock
LOCAL_MODEL_PATH=models/gemma-3-1b-it-Q4_K_M.gguf
APPS_SCRIPT_WEBHOOK_URL=
APPS_SCRIPT_TOKEN=
GOOGLE_SERVICE_ACCOUNT_JSON=
GOOGLE_SHEET_URL=
GOOGLE_SHEET_ID=
GOOGLE_WORKSHEET_NAME=Interview Tracker
ALLOW_PARTIAL_UPDATES=false
WIZ_ENABLED=false
WIZ_CONFIG_PATH=config/wiz_bulbs.yaml
WIZ_UDP_PORT=38899
WIZ_TIMEOUT_SECONDS=1.0
WIZ_DEFAULT_ROOM=bedroom
WIZ_STATUS_LIGHT_ENABLED=false
WIZ_STATUS_LIGHT_ROOM=bedroom
WIZ_STATUS_SUCCESS_COLOR=green
WIZ_STATUS_ERROR_COLOR=red
WIZ_STATUS_CLARIFICATION_COLOR=warm_white
WIZ_STATUS_BRIGHTNESS=70
API_TOKEN=change-me
```

Do not commit `.env`, model files, service-account JSON, or token scratch files.

## Runtime Modes

### Mock Mode

Use this for local development and tests.

```env
MODEL_MODE=mock
SHEETS_MODE=mock
API_TOKEN=change-me
```

Run:

```bash
uvicorn app.main:app --reload
```

Test:

```powershell
curl -X POST http://localhost:8000/agent/command ^
  -H "Content-Type: application/json" ^
  -H "Authorization: Bearer change-me" ^
  -d "{\"text\":\"HR from Acme said my round 3 is completed and next round is scheduled next Monday\",\"source\":\"mobile_app\",\"timezone\":\"Asia/Kolkata\"}"
```

### Local Gemma Mode

Place a GGUF model under `models/`, for example:

```text
models/gemma-3-1b-it-Q4_K_M.gguf
```

Configure:

```env
MODEL_MODE=local
LOCAL_MODEL_PATH=models/gemma-3-1b-it-Q4_K_M.gguf
```

Install `llama-cpp-python` when you enable local mode:

```bash
pip install llama-cpp-python
```

`llama-cpp-python` may require native build tools, especially on Raspberry Pi. Mock mode remains useful while model setup is being tuned.

### Apps Script Sheets Mode

Use this when you want a Raspberry Pi to update Google Sheets without storing Google service-account credentials locally.

1. Open your Google Sheet.
2. Go to `Extensions > Apps Script`.
3. Paste [documents/APPS_SCRIPT_WEBAPP.gs](documents/APPS_SCRIPT_WEBAPP.gs).
4. Replace `REPLACE_WITH_APPS_SCRIPT_TOKEN`.
5. Set `WORKSHEET_NAME` if needed.
6. Deploy as a Web App.

Deployment settings:

```text
Execute as: Me
Who has access: Anyone
Use the /exec URL
```

Configure `.env`:

```env
SHEETS_MODE=appscript
APPS_SCRIPT_WEBHOOK_URL=https://script.google.com/macros/s/your-deployment-id/exec
APPS_SCRIPT_TOKEN=your-apps-script-secret
```

After every Apps Script change, deploy a new version.

### Philips WiZ Bulb Control

Use this when the Raspberry Pi is on the same Wi-Fi network as Philips WiZ Connected bulbs.

Copy the example config:

```bash
cp config/wiz_bulbs.example.yaml config/wiz_bulbs.yaml
```

Edit `config/wiz_bulbs.yaml`:

```yaml
rooms:
  bedroom:
    aliases:
      - bedroom
      - bedroom light
      - bedroom bulb
    bulbs:
      - name: bedroom-main
        ip: 192.168.1.50
```

Configure `.env`:

```env
WIZ_ENABLED=true
WIZ_CONFIG_PATH=config/wiz_bulbs.yaml
WIZ_DEFAULT_ROOM=bedroom
```

Control uses the same command endpoint:

```text
POST /agent/command
Authorization: Bearer <API_TOKEN>
Content-Type: application/json
```

Example:

```powershell
curl -X POST http://localhost:8000/agent/command ^
  -H "Content-Type: application/json" ^
  -H "Authorization: Bearer change-me" ^
  -d "{\"text\":\"Turn bedroom light red\"}"
```

Supported examples:

```text
Turn bedroom light red
Change bedroom bulb to blue
Switch off the bedroom room light
Set bedroom brightness to 40 percent
Make the light warm white
```

The WiZ tool sends local UDP JSON commands to port `38899`; no cloud account is required.

### Sheet Status Light

You can use a configured WiZ bulb as a visual status indicator after interview sheet updates.

```env
WIZ_ENABLED=true
WIZ_STATUS_LIGHT_ENABLED=true
WIZ_STATUS_LIGHT_ROOM=bedroom
WIZ_STATUS_SUCCESS_COLOR=green
WIZ_STATUS_ERROR_COLOR=red
WIZ_STATUS_CLARIFICATION_COLOR=warm_white
WIZ_STATUS_BRIGHTNESS=70
```

Mapping:

```text
created/updated -> green
error -> red
ignored/needs_clarification -> warm white
```

The status-light hook is non-blocking for the sheet workflow. If bulb control fails, the sheet response still returns and includes `status_light_result`.

### Google Sheets API Mode

Use this if you prefer direct Google Sheets API access through a service account.

1. Create a Google Cloud service account.
2. Download its JSON credentials.
3. Share the target sheet with the service account email.
4. Configure `.env`:

```env
SHEETS_MODE=google
GOOGLE_SERVICE_ACCOUNT_JSON=path/to/service_account.json
GOOGLE_SHEET_URL=https://docs.google.com/spreadsheets/d/your-sheet-id/edit
GOOGLE_SHEET_ID=your-sheet-id
GOOGLE_WORKSHEET_NAME=Interview Tracker
```

Public sharing is useful for manual inspection, but API writes still require credentials in this mode.

## API

Health:

```text
GET /health
```

Agent command:

```text
POST /agent/command
Authorization: Bearer <API_TOKEN>
Content-Type: application/json
```

Body:

```json
{
  "text": "HR from Acme said my round 3 is completed and next round is scheduled next Monday",
  "source": "mobile_app",
  "timezone": "Asia/Kolkata"
}
```

WiZ body:

```json
{
  "text": "Set bedroom brightness to 40 percent",
  "source": "mobile_app"
}
```

Example response:

```json
{
  "category": "interview",
  "action": "created",
  "company": "Acme",
  "extracted": {
    "company": "Acme",
    "current_round": "Round 3"
  },
  "sheet_result": {
    "action": "created",
    "company": "Acme"
  },
  "confidence": 0.9,
  "message": "Created interview tracker row for Acme."
}
```

## Debugging

Each completed request logs a single trace line through Uvicorn:

```text
agent_command_completed workflow=interview trace=node=receive_input -> edge=receive_input->classify_conversation -> ... -> edge=finalize_response->END category=interview action=created company=Acme tool=appscript_sheets_interview_tracker
agent_command_completed workflow=wiz trace=node=receive_input -> edge=receive_input->classify_light_request -> ... -> edge=finalize_response->END category=wiz_light action=controlled room=bedroom tool=wiz_light_controller
```

This helps confirm which node, edge, tool, and final response path ran.

## Tests

```bash
python -m pytest
```

Tests cover auth, mock extraction, JSON parsing around local model output, tool registry loading, mock sheet updates, Apps Script tool behavior, sheet ID parsing, WiZ natural-language parsing, WiZ API behavior, and status-light mapping.

## Troubleshooting

- `401 Missing bearer token`: include `Authorization: Bearer <API_TOKEN>`.
- `403 Invalid bearer token`: make sure the request token matches `.env`.
- Apps Script `Unauthorized`: `APPS_SCRIPT_TOKEN` does not match the token in Apps Script.
- Apps Script `Worksheet not found`: set `WORKSHEET_NAME` or use the first worksheet fallback in the script.
- Apps Script HTML response: redeploy as a Web App and use the `/exec` URL.
- WiZ config not found: copy `config/wiz_bulbs.example.yaml` to `config/wiz_bulbs.yaml`.
- WiZ bulb does not respond: confirm the Raspberry Pi and bulb are on the same Wi-Fi network and the bulb IP is correct.
- Local model JSON errors: use mock mode to validate the pipeline, then tune the local model prompt/settings.
- Raspberry Pi install issues: install build tools and CMake, then retry dependency installation.

## Security Notes

- Keep `.env` out of Git.
- Do not commit GGUF model files.
- Do not commit Google service-account JSON.
- Use a long random `API_TOKEN`.
- Use a separate long random `APPS_SCRIPT_TOKEN`.
- Treat Apps Script Web App URLs as sensitive.
- Keep `config/wiz_bulbs.yaml` local if it contains private LAN IPs.

## License

MIT. See [LICENSE](LICENSE).

