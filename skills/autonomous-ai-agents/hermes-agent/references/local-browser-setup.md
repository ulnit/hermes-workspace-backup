# Local Browser Setup (agent-browser + Chromium)

Quick setup for the `browser` toolset using local headless Chromium.
No Browserbase API key needed — zero-cost alternative.

## Prerequisites

- Node.js and npm (for `agent-browser`)
- Chromium installed (`chromium-browser` or `chromium`)

## Install

```bash
npm install -g agent-browser
```

Verify:
```bash
npx agent-browser --version
# → agent-browser 0.27.0
```

## Smoke test

```bash
npx agent-browser navigate "https://httpbin.org/get" --timeout 15
npx agent-browser snapshot
```

## Enable in Hermes

```bash
hermes tools enable browser
```

Then `/reset` the session for the browser tool to be discovered.

## Platforms tested

- Raspberry Pi 5 (ARM64/aarch64, Debian trixie, Chromium 147) — works
- No special architecture-specific steps needed

## Notes

- This uses `npx agent-browser` directly — same backend as Hermes's
  `browser_navigate`, `browser_snapshot`, etc.
- Headless Chromium auto-detected. No `--engine` flag needed.
- If Camofox is also wanted: `pip install camoufox` + set `CAMOFOX_URL`
  in `.env`. But agent-browser alone suffices for most work.
- Slow SPA pages (React/Angular) may need `--timeout 30` on Pi.
- **Resource-constrained host (e.g. Raspberry Pi)?** Offload Chromium to
  a LAN machine with [remote CDP setup](references/remote-cdp-setup.md).
  The Pi only sends CDP commands; rendering happens remotely.