# Chrome Extension Automation — Hard Limits

When automating Chrome/Chromium extension installation on a Linux desktop, these are the walls you WILL hit. Do not waste time trying to bypass them — they are intentional Chromium security features.

## The `debugger` Permission Wall

Extensions that request the `debugger` permission (like OpenCLI) CANNOT be fully automated:

- `--load-extension=/path/to/ext` — loads the extension and starts its service worker ✓
- Service worker appears in CDP target list (`chrome-extension://<id>/...`) ✓
- Extension connects to localhost daemon — **BLOCKED** unless user explicitly approved `debugger` ✗

The `debugger` permission requires explicit user approval in `chrome://extensions` → extension details → toggle "Debugger" on. No command-line flag, preference file, or CDP command can bypass this.

## What `--load-extension` Actually Does

```bash
chromium --load-extension=/path/to/ext --enable-extensions
```

Loads the extension as an "unpacked" development extension. The service worker runs, but:
- Extension does NOT appear in `chrome://extensions` list (it's hidden from normal view)
- Dangerous permissions (`debugger`) are NOT auto-granted
- The extension IS visible via CDP: `curl http://localhost:9222/json` shows the service worker

## What You CAN Automate

### Loading an unpacked extension via UI
1. Navigate to `chrome://extensions` with the browser tool
2. Click "Developer mode" toggle
3. Click "Load unpacked" → native file dialog opens
4. Use `wtype` to type the path into the dialog: `wtype "/tmp/opencli-ext"` then `wtype -k Return`
5. Extension appears in the list with a warning about permissions

### Verifying extension is loaded
```bash
curl -s http://localhost:9222/json | python3 -c "
import sys, json
for t in json.load(sys.stdin):
    if 'chrome-extension' in t.get('url',''):
        print(f'Loaded: {t[\"title\"]}')
"
```

### What you CANNOT automate
- Clicking the "Allow debugger" permission toggle (it's inside the extension details page, CSS-selectable but the actual permission grant is handled by a native Chromium dialog)
- Accepting the "This extension requires new permissions" banner (native dialog)

## Workaround: Download Extension from GitHub

When Chrome Web Store is blocked (GFW):
```bash
# Find the extension release
curl -sL "https://api.github.com/repos/<owner>/<repo>/releases/latest" | grep browser_download_url

# Download and extract
curl -sL -o /tmp/ext.zip "<download_url>"
unzip -o /tmp/ext.zip -d /tmp/ext-dir
```

## The Bottom Line

If an extension needs `debugger` permission, you MUST tell the user to manually approve it. There is no automation path. Stop after loading the extension and clearly state what the user needs to click. Do not spend 20+ rounds trying to bypass this — it's a Chromium security invariant, not a configuration issue.