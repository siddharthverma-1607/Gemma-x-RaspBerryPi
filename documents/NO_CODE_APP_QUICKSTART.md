# Google AppSheet No-Code App Quickstart

This guide shows how to create a simple Google AppSheet app that sends natural language commands to the FastAPI agent through the single endpoint:

```text
POST /agent/command
```

The same endpoint handles both workflows:

```text
Interview/application updates -> sheet workflow
Philips WiZ light commands -> WiZ workflow
```

On Android, users can tap the text field and use the keyboard microphone to dictate commands.

## What You Will Build

```text
Android / Web AppSheet app
        |
        | user types or voice-dictates command
        v
Google Sheet row
        |
        | AppSheet automation webhook
        v
FastAPI /agent/command
        |
        | internal workflow router
        v
Interview tracker update OR WiZ bulb control
```

Example user commands:

```text
HR from Atari confirmed that my technical round 2 is cleared and next round is today at 4:30 pm
Turn bedroom light red
Set bedroom brightness to 40 percent
Make the light warm white
```

## Important Networking Requirement

AppSheet webhooks must reach your FastAPI URL.

If FastAPI runs only on your LAN:

```text
http://192.168.1.25:8000
```

AppSheet cloud automations usually cannot call it directly. Use one of these:

```text
Cloudflare Tunnel
Tailscale Funnel
ngrok
HTTPS reverse proxy
```

Your final AppSheet webhook URL should look like:

```text
https://your-public-fastapi-url/agent/command
```

For local-only testing without public exposure, use curl or a local dashboard instead. AppSheet is best once the API has a reachable HTTPS URL.

## FastAPI Prerequisites

Start the API:

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Check health:

```text
https://your-public-fastapi-url/health
```

Required `.env` value:

```env
API_TOKEN=your-long-random-token
```

Optional interview tracker:

```env
SHEETS_MODE=appscript
APPS_SCRIPT_WEBHOOK_URL=https://script.google.com/macros/s/your-deployment-id/exec
APPS_SCRIPT_TOKEN=your-apps-script-secret
```

Optional WiZ control:

```env
WIZ_ENABLED=true
WIZ_CONFIG_PATH=config/wiz_bulbs.yaml
WIZ_DEFAULT_ROOM=bedroom
```

## Step 1: Create The Google Sheet

Create a new Google Sheet named:

```text
Agent Command App
```

Create a tab named:

```text
Commands
```

Add these headers in row 1:

```text
Command ID
Created At
Command Text
Source
Timezone
Status
Workflow
Result Message
Raw Response
Notes
```

Recommended column meaning:

```text
Command ID
Unique key for AppSheet.

Created At
Timestamp when the row is created.

Command Text
The natural language request dictated or typed by the user.

Source
Where the command came from. Example: appsheet.

Timezone
Default timezone for interview date parsing.

Status
pending, sent, error, done.

Workflow
Optional display field. The FastAPI response returns interview or wiz.

Result Message
Optional display field for the FastAPI response message.

Raw Response
Optional text field if you later write API output back.

Notes
Optional user notes.
```

Example row:

```text
Command ID: auto-generated
Created At: current timestamp
Command Text: Turn bedroom light red
Source: appsheet
Timezone: Asia/Kolkata
Status: pending
```

## Step 2: Create The AppSheet App

1. Open AppSheet.
2. Choose `Create > App > Start with existing data`.
3. Select the Google Sheet `Agent Command App`.
4. Select the `Commands` table.
5. Let AppSheet generate the app.

## Step 3: Configure The Commands Table

In AppSheet, open:

```text
Data > Columns > Commands
```

Set column types:

```text
Command ID: Text
Created At: DateTime
Command Text: LongText
Source: Text
Timezone: Text
Status: Enum
Workflow: Text
Result Message: LongText
Raw Response: LongText
Notes: LongText
```

Set `Command ID` as the key:

```text
Key: ON
Editable: OFF
Initial value: UNIQUEID()
```

Set `Created At`:

```text
Editable: OFF
Initial value: NOW()
```

Set `Source`:

```text
Initial value: "appsheet"
```

Set `Timezone`:

```text
Initial value: "Asia/Kolkata"
```

Set `Status` as Enum values:

```text
pending
sent
done
error
```

Set `Status` initial value:

```text
"pending"
```

## Step 4: Create A Clean Form UI

Open:

```text
UX > Views
```

Create or edit a form view:

```text
View name: New Command
For this data: Commands
View type: form
Position: primary
```

Show only the fields users need:

```text
Command Text
Timezone
Notes
```

Hide or make read-only:

```text
Command ID
Created At
Source
Status
Workflow
Result Message
Raw Response
```

Recommended display names:

```text
Command Text -> What should I do?
Timezone -> Timezone
Notes -> Notes
```

On Android, the `What should I do?` field will open the normal keyboard. Tap the microphone icon to dictate.

## Step 5: Create The Webhook Automation

Open:

```text
Automation > Bots
```

Create a bot:

```text
Name: Send command to FastAPI agent
Event: Data change
Table: Commands
Adds only: ON
```

Optional event condition:

```text
[Status] = "pending"
```

Create a process step:

```text
Task type: Webhook
Name: POST command to FastAPI
```

Webhook settings:

```text
URL: https://your-public-fastapi-url/agent/command
HTTP Verb: POST
Content Type: JSON
```

Headers:

```text
Content-Type: application/json
Authorization: Bearer YOUR_API_TOKEN
```

Body:

```json
{
  "text": "<<[Command Text]>>",
  "source": "appsheet",
  "timezone": "<<IF(ISBLANK([Timezone]), \"Asia/Kolkata\", [Timezone])>>"
}
```

The FastAPI app decides the workflow automatically:

```text
Light/bulb/brightness/color command -> WiZ workflow
HR/interview/round/application update -> interview workflow
```

## Step 6: Mark Rows As Sent

Add another process step after the webhook:

```text
Task type: Data: set the values of some columns in this row
Name: Mark command as sent
```

Set:

```text
Status = "sent"
```

This confirms the webhook task ran. The actual workflow result is visible in FastAPI logs and downstream tools, such as the interview tracker sheet or WiZ bulb.

## Step 7: Test In AppSheet Preview

In the AppSheet editor:

1. Open the app preview.
2. Add a new command.
3. Enter:

```text
Turn bedroom light red
```

4. Save.
5. Check FastAPI logs for:

```text
agent_command_completed workflow=wiz ...
```

Then test an interview update:

```text
HR from Acme said my round 3 is completed and next round is scheduled next Monday
```

Check FastAPI logs for:

```text
agent_command_completed workflow=interview ...
```

## Step 8: Test On Android

1. Install the AppSheet app from Google Play, or open the app link in a browser.
2. Open your app.
3. Tap `+` or the `New Command` form.
4. Tap the `What should I do?` text field.
5. Tap the Android keyboard microphone.
6. Dictate:

```text
Set bedroom brightness to 40 percent
```

7. Save the form.
8. Confirm the bulb changes or the interview tracker updates.

## Step 9: Publish / Deploy The App

In AppSheet:

1. Open `Manage`.
2. Review warnings under deployment checks.
3. Fix required warnings.
4. Set the app as deployed when ready.
5. Share the app with your Google account or selected users.

For personal testing, you can usually use the app in preview/prototype mode. For broader usage, check AppSheet’s current plan limits and requirements.

## Optional: Show Result Back In AppSheet

The basic setup is one-way:

```text
AppSheet -> FastAPI -> Sheet/WiZ
```

If you want `Workflow`, `Result Message`, and `Raw Response` filled automatically in the AppSheet row, use one of these approaches:

```text
Option A: Apps Script wrapper
AppSheet calls Apps Script, Apps Script calls FastAPI, then writes response fields back to the row.

Option B: FastAPI callback
AppSheet sends Command ID to FastAPI, and FastAPI updates the Google Sheet row through Google Sheets API or Apps Script.
```

Start with one-way mode first. It is much easier to debug.

## Single Endpoint Reference

Endpoint:

```text
POST /agent/command
Authorization: Bearer <API_TOKEN>
Content-Type: application/json
```

Interview request:

```json
{
  "text": "HR from Acme said my round 3 is completed and next round is scheduled next Monday",
  "source": "appsheet",
  "timezone": "Asia/Kolkata"
}
```

WiZ request:

```json
{
  "text": "Turn bedroom light red",
  "source": "appsheet",
  "timezone": "Asia/Kolkata"
}
```

Example response:

```json
{
  "workflow": "wiz",
  "category": "wiz_light",
  "action": "controlled",
  "room": "bedroom",
  "extracted": {
    "room": "bedroom",
    "action": "set_color",
    "color": "red"
  },
  "tool_result": {
    "action": "controlled"
  },
  "confidence": 0.95,
  "message": "Controlled WiZ light for bedroom."
}
```

## Troubleshooting

`403 Invalid bearer token`

The `Authorization` header does not match `API_TOKEN`.

`AppSheet webhook cannot connect`

Use a public HTTPS URL for FastAPI. AppSheet cloud automations cannot reliably call private LAN URLs.

`FastAPI logs show workflow=interview for a bulb command`

Include a light target word such as `light`, `bulb`, `lamp`, `brightness`, or `color`.

`FastAPI logs show workflow=wiz for a normal sentence`

Rephrase the command or tighten the router rules in `app/agent/router.py`.

`WiZ command succeeds but bulb does not change`

Confirm `WIZ_ENABLED=true`, the Pi and bulb are on the same Wi-Fi, and the IP in `config/wiz_bulbs.yaml` is correct.

## Security Notes

- Use a long random `API_TOKEN`.
- Do not commit `.env`.
- Do not paste real tokens into AppSheet screenshots or public issues.
- Prefer HTTPS for any AppSheet webhook URL.
- Do not expose the FastAPI app publicly without authentication and network protection.
