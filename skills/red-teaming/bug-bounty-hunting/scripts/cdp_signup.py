#!/usr/bin/env python3
"""CDP WebSocket browser automation for bug bounty signup/IDOR testing.

Requires: pip3 install --break-system-packages websockets
Usage:    Edit TARGET_URL and the evaluate() form-fill JS, then run.
          python3 cdp_signup.py

The remote browser runs on 192.168.1.12:9222, tunneled to localhost:9223.
"""
import json, urllib.request, asyncio, websockets, time

TARGET_URL = "https://target.com/signup"
CDP_URL = "http://localhost:9223"

async def main():
    # Connect to any open page
    req = urllib.request.Request(f"{CDP_URL}/json")
    pages = json.loads(urllib.request.urlopen(req).read())

    async with websockets.connect(pages[0]['webSocketDebuggerUrl']) as cdp:
        mid = [0]

        async def send(method, params=None):
            mid[0] += 1
            await cdp.send(json.dumps({
                "id": mid[0], "method": method, "params": params or {}
            }))

        async def recv(timeout=3):
            try:
                return json.loads(await asyncio.wait_for(cdp.recv(), timeout))
            except:
                return None

        # Enable domains
        await send("Page.enable"); await recv()
        await send("Runtime.enable"); await recv()
        await send("Network.enable"); await recv()

        # Navigate
        print(f"→ {TARGET_URL}")
        await send("Page.navigate", {"url": TARGET_URL})

        # Wait for load event
        for i in range(30):
            msg = await recv(timeout=2)
            if msg and msg.get("method") == "Page.loadEventFired":
                print(f"  loaded in {i*2}s")
                break
            elif msg and msg.get("method") == "Network.requestWillBeSent":
                r = msg["params"]["request"]
                if r["method"] == "POST":
                    print(f"  POST {r['url'][:80]}")

        # Wait for JS hydration (SPAs need this)
        await asyncio.sleep(3)

        # --- Inspect the page ---
        await send("Runtime.evaluate", {
            "expression": "JSON.stringify({"
            "url: window.location.href, "
            "title: document.title, "
            "inputs: [...document.querySelectorAll('input')].length, "
            "text: document.body.innerText?.slice(0, 200)"
            "})",
            "returnByValue": True
        })
        r = await recv(timeout=5)
        if r and "result" in r:
            val = r["result"].get("result", {}).get("value", "")
            print(f"  PAGE: {val[:500]}")

        # --- Fill form (customize this section) ---
        await send("Runtime.evaluate", {
            "expression": """
            (() => {
                const inputs = document.querySelectorAll('input');
                if (inputs.length === 0) return 'SPA not hydrated';
                // Fill email
                for (let i of inputs) {
                    if (i.type === 'email' || i.name?.includes('email')) {
                        const setter = Object.getOwnPropertyDescriptor(
                            HTMLInputElement.prototype, 'value'
                        ).set;
                        setter.call(i, 'test@example.com');
                        i.dispatchEvent(new Event('input', {bubbles: true}));
                        i.dispatchEvent(new Event('change', {bubbles: true}));
                        return 'filled: ' + i.value;
                    }
                }
                return 'no email input found';
            })()
            """,
            "returnByValue": True
        })
        r = await recv(timeout=5)
        if r and "result" in r:
            print(f"  FILL: {r['result'].get('result',{}).get('value','')}")

        # --- Capture POST requests ---
        captured = []

        async def listen():
            for i in range(60):
                try:
                    msg = await asyncio.wait_for(cdp.recv(), timeout=1)
                    if msg and msg.get("method") == "Network.requestWillBeSent":
                        r = msg["params"]["request"]
                        if r["method"] == "POST":
                            entry = f"POST {r['url']}"
                            if r.get("postData"):
                                entry += f"\n  DATA: {r['postData'][:500]}"
                            captured.append(entry)
                            print(f"  CAPTURED: {entry}")
                except:
                    break

        listener = asyncio.create_task(listen())

        # --- Click submit ---
        await send("Runtime.evaluate", {
            "expression": """
            [...document.querySelectorAll('button')]
                .find(b => b.type === 'submit' || b.textContent.includes('Continue'))
                ?.click();
            'clicked'
            """,
            "returnByValue": True
        })
        await recv(timeout=3)
        await asyncio.sleep(4)

        listener.cancel()
        print(f"\n  Captured {len(captured)} POST requests")
        for e in captured:
            print(f"  {e}")

        # Final URL
        await send("Runtime.evaluate", {
            "expression": "window.location.href",
            "returnByValue": True
        })
        r = await recv(timeout=3)
        if r and "result" in r:
            print(f"  Final URL: {r['result'].get('result',{}).get('value','')}")

if __name__ == "__main__":
    asyncio.run(main())