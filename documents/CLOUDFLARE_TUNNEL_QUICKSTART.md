# Cloudflare Tunnel Quickstart For Raspberry Pi

This guide shows how to expose the FastAPI agent securely over HTTPS using Cloudflare Tunnel, so tools like Google AppSheet can call:

```text
https://agent.your-domain.com/agent/command
```

Cloudflare Tunnel avoids opening router ports directly to the Raspberry Pi. The Pi runs `cloudflared`, which creates an outbound tunnel to Cloudflare.

Cloudflare has a free Zero Trust plan entry point, but pricing and limits can change. Check Cloudflare’s current plan page before relying on it for anything commercial.

## Target Architecture

```text
AppSheet / Android / Web
        |
        | HTTPS
        v
Cloudflare
        |
        | Cloudflare Tunnel
        v
Raspberry Pi cloudflared
        |
        | http://localhost:8000
        v
FastAPI /agent/command
```

## Prerequisites

You need:

```text
Cloudflare account
A domain managed by Cloudflare DNS
Raspberry Pi running FastAPI
cloudflared installed on the Pi
```

FastAPI should run locally on the Pi:

```bash
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Use `127.0.0.1` so FastAPI is only reachable locally from the Pi. Cloudflare Tunnel will provide the public HTTPS entry.

## Step 1: Install cloudflared On Raspberry Pi

On Raspberry Pi OS, install the Debian package from Cloudflare’s downloads page or package repository.

Check installation:

```bash
cloudflared --version
```

## Step 2: Login cloudflared

Run:

```bash
cloudflared tunnel login
```

This opens a browser authorization flow. Select your Cloudflare domain.

If you are working headless over SSH, copy the printed URL into a browser on your laptop, authenticate, then return to the Pi terminal.

## Step 3: Create A Tunnel

Create a named tunnel:

```bash
cloudflared tunnel create pi-interview-agent
```

List tunnels:

```bash
cloudflared tunnel list
```

Note the tunnel ID.

## Step 4: Create Tunnel Config

Create the config directory:

```bash
mkdir -p ~/.cloudflared
```

Create:

```text
~/.cloudflared/config.yml
```

Example:

```yaml
tunnel: <TUNNEL_ID>
credentials-file: /home/pi/.cloudflared/<TUNNEL_ID>.json

ingress:
  - hostname: agent.your-domain.com
    service: http://127.0.0.1:8000
  - service: http_status:404
```

Replace:

```text
<TUNNEL_ID>
agent.your-domain.com
your-domain.com
```

## Step 5: Add DNS Route

Create a Cloudflare DNS route:

```bash
cloudflared tunnel route dns pi-interview-agent agent.your-domain.com
```

This creates a DNS record pointing the hostname to your tunnel.

## Step 6: Run The Tunnel

Start manually first:

```bash
cloudflared tunnel run pi-interview-agent
```

In another terminal, test:

```bash
curl https://agent.your-domain.com/health
```

Expected response:

```json
{
  "status": "ok"
}
```

Your actual response also includes mode flags like `model_mode`, `sheets_mode`, and `wiz_enabled`.

## Step 7: Install As A Service

After manual testing works:

```bash
sudo cloudflared service install
sudo systemctl enable cloudflared
sudo systemctl start cloudflared
sudo systemctl status cloudflared
```

Check logs:

```bash
journalctl -u cloudflared -f
```

## Step 8: Use With AppSheet

In AppSheet webhook settings:

```text
URL: https://agent.your-domain.com/agent/command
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

## Security Layer 1: Keep FastAPI Bearer Auth

Cloudflare Tunnel does not replace your app token.

Keep:

```env
API_TOKEN=your-long-random-token
```

Every request should include:

```text
Authorization: Bearer your-long-random-token
```

## Security Layer 2: Protect Browser Access With Cloudflare Access

For browser access, add a Cloudflare Access application:

```text
Cloudflare Zero Trust dashboard
Access
Applications
Add an application
Self-hosted
```

Application domain:

```text
agent.your-domain.com
```

Policy example:

```text
Allow only your email address
```

Important AppSheet note:

```text
If Cloudflare Access blocks all unauthenticated requests, AppSheet webhooks may fail because they cannot complete an interactive login.
```

For AppSheet, you usually have two practical options:

```text
Option A
Do not put Access in front of /agent/command.
Rely on the FastAPI bearer token plus an unguessable API_TOKEN.

Option B
Use a separate hostname for AppSheet webhooks, for example:
agent-api.your-domain.com
and keep a separate browser-protected hostname for human access.
```

For this project, Option A is the simplest:

```text
Cloudflare Tunnel + HTTPS + FastAPI Bearer token
```

## Recommended Setup For This Project

Use:

```text
https://agent.your-domain.com/agent/command
```

Protect with:

```text
Long random API_TOKEN
Cloudflare HTTPS
FastAPI bound to 127.0.0.1
No router port forwarding
```

Avoid:

```text
Exposing uvicorn directly to the internet
Using API_TOKEN=change-me
Committing .env
Sharing your tunnel hostname and token publicly
```

## Test Commands

Health:

```bash
curl https://agent.your-domain.com/health
```

Interview command:

```bash
curl -X POST https://agent.your-domain.com/agent/command \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_API_TOKEN" \
  -d '{"text":"HR from Acme said my round 3 is completed and next round is scheduled next Monday","source":"cloudflare_test","timezone":"Asia/Kolkata"}'
```

WiZ command:

```bash
curl -X POST https://agent.your-domain.com/agent/command \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_API_TOKEN" \
  -d '{"text":"Turn bedroom light red","source":"cloudflare_test","timezone":"Asia/Kolkata"}'
```

## Troubleshooting

`404 from Cloudflare`

Check the hostname in `config.yml` and the tunnel DNS route.

`502 Bad Gateway`

FastAPI may not be running, or the tunnel service points to the wrong local port.

`403 Invalid bearer token`

The AppSheet/curl `Authorization` header does not match `.env` `API_TOKEN`.

`AppSheet webhook fails`

Confirm AppSheet is calling the public HTTPS URL, not `localhost` or a private `192.168.x.x` address.

`cloudflared service starts but hostname fails`

Check:

```bash
cloudflared tunnel list
cloudflared tunnel info pi-interview-agent
journalctl -u cloudflared -f
```

## Sources

- Cloudflare Tunnel docs: https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/
- Cloudflare Zero Trust plans page: https://www.cloudflare.com/plans/zero-trust-services/
