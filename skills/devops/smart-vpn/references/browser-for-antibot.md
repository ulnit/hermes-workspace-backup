# Browser for Anti-Bot Bypass

When Cloudflare Bot Management, Castle, DataDome, or similar services block
automated requests even through VPN, a real browser with full JS execution
on a different IP is the most reliable bypass.

## Architecture

```
┌─────────────────┐     SSH / CDP        ┌────────────────────────┐
│  Low-power Pi    │ ←─────────────────→ │  Remote machine        │
│  (sends CDP cmds)│                     │  (runs headless Chrome)│
└─────────────────┘                     └────────────────────────┘
```

The remote machine's IP is different from the Pi's, and Chrome's real
browser fingerprint passes anti-bot detection that curl cannot.

## Chrome CDP Setup on Remote Machine

### systemd Service (`/etc/systemd/system/chrome-cdp.service`)

```
[Service]
ExecStart=/usr/bin/google-chrome-stable \
  --headless=new \
  --disable-gpu \
  --no-sandbox \
  --disable-dev-shm-usage \
  --remote-debugging-port=9222 \
  --remote-debugging-address=0.0.0.0 \
  --remote-allow-origins=* \
  --window-size=1920,1080
Restart=always
```

**Critical flag**: `--remote-allow-origins=*` — without this, Chrome 148+
rejects WebSocket connections from non-browser origins (Python websocket
library, Node.js ws, etc.) with `Handshake status 403 Forbidden`.

### SSH Tunnel from Pi

```bash
autossh -M 0 -N -L 9223:127.0.0.1:9222 root@192.168.1.12
```

Then set in `~/.hermes/.env`:
```
AGENT_BROWSER_CDP_URL=http://localhost:9223
```

### Direct CDP Control (Python)

```python
import websocket, json

ws = websocket.create_connection("ws://127.0.0.1:9222/devtools/page/PAGE_ID")

def cmd(method, params=None, timeout=10):
    """Send CDP command and return matching response (filters events)"""
    mid += 1
    ws.send(json.dumps({"id": mid, "method": method, "params": params or {}}))
    ws.settimeout(timeout)
    while True:
        r = json.loads(ws.recv())
        if r.get("id") == mid:
            return r
```

Key pitfall: `cmd()` must loop past CDP events (e.g.
`Runtime.executionContextCreated`) that arrive between the command and its
response. A naive `send + recv` will get the wrong message.

### Signup Form Automation Pattern

1. `Page.navigate` to signup page → wait for `Page.loadEventFired`
2. Fill inputs using `Runtime.evaluate` with React-compatible value setting:
   ```js
   var s = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value").set;
   s.call(input, "email@example.com");
   input.dispatchEvent(new Event("input", {bubbles: true}));
   ```
3. Click submit button found by text content matching
4. Wait for `Network.responseReceived` to confirm API response

## Anti-Bot Services Behavior

| Service | Detection Method | Bypass |
|---------|-----------------|--------|
| Cloudflare BM | TLS fingerprint + JS challenge + IP reputation | Real Chrome on different IP ✅ |
| Castle | IP + email domain + browser fingerprint | Real Chrome + different IP + new email domain |
| DataDome | JS fingerprint + behavioral analysis | Real Chrome + human-like timing |

VPN alone does NOT bypass any of these — they operate at the application layer.