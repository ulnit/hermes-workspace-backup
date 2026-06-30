---
name: linux-desktop-control
description: Control Linux desktop — keyboard input, mouse clicks, screenshots. Wayland-native via wtype + grim + ydotool.
version: 1.0.0
platforms: [linux]
---

# Linux Desktop Control

Control keyboard, mouse, and take screenshots on a Linux desktop (Wayland/X11).
Uses native Wayland tools — works in the background, doesn't steal focus.

## Prerequisites

### Install system packages

```bash
# Wayland keyboard input
sudo apt-get install -y wtype

# Wayland screenshot
sudo apt-get install -y grim

# Wayland mouse control (build from source — no Debian package)
sudo apt-get install -y scdoc git
git clone https://github.com/ReimuNotMoe/ydotool.git /tmp/ydotool
cd /tmp/ydotool
mkdir build && cd build
cmake .. && make -j$(nproc)
sudo make install
# Start the daemon (requires root or user in input group)
sudo ydotoold &
```

**Alternative mouse (Python evdev):** If ydotool build fails, install `python3-evdev`:
```bash
sudo apt-get install -y python3-evdev
```
Then set up uinput permissions and use the script at `scripts/mouse.py` for mouse control.

### uinput Permission Setup

Required for evdev-based mouse control. Do this once:

```bash
# 1. Add udev rule
echo 'KERNEL=="uinput", GROUP="input", MODE="0660"' | sudo tee /etc/udev/rules.d/99-hermes-uinput.rules
sudo udevadm control --reload-rules
sudo udevadm trigger

# 2. CRITICAL: udev trigger does NOT refresh /dev/uinput (it's a static device node).
#    Must explicitly fix permissions after creating the rule:
sudo chmod 660 /dev/uinput && sudo chgrp input /dev/uinput

# 3. Add user to input group (then log out and back in)
sudo usermod -aG input $USER

# 4. Verify — must show crw-rw---- and group "input"
ls -la /dev/uinput
```

### Verify

```bash
# Screenshot
grim /tmp/test.png && file /tmp/test.png

# Keyboard (must have a focused window on the Wayland desktop)
wtype "hello"

# Mouse — evdev uinput test
python3 -c "from evdev import UInput,ecodes as e; ui=UInput({e.EV_REL:[e.REL_X,e.REL_Y],e.EV_KEY:[e.BTN_LEFT]},name='test'); ui.syn(); ui.close(); print('uinput OK')"

# ydotool (if installed)
which ydotool && echo "ydotool OK"
```

## Tool Reference

### Screenshot (grim)

```bash
# Full screen
grim /tmp/screenshot.png

# Specific output/monitor
grim -o DP-1 /tmp/screenshot.png

# Selected region (interactive)
grim -g "$(slurp)" /tmp/screenshot.png
```

### Keyboard Input (wtype)

```bash
# Type text
wtype "Hello, world!"

# Key combos (modifier syntax)
wtype -M ctrl c          # Ctrl+C
wtype -M ctrl shift t    # Ctrl+Shift+T
wtype -M alt F4          # Alt+F4

# Special keys
wtype -k Return
wtype -k Escape
wtype -k Tab
wtype -k BackSpace
```

### Mouse Control (ydotool)

```bash
# Move mouse to coordinates
ydotool mousemove --absolute 800 400

# Click
ydotool click 0x40   # left click

# Right click
ydotool click 0x80

# Middle click
ydotool click 0x100

# Double click (two left clicks)
ydotool click 0x40 && sleep 0.1 && ydotool click 0x40

# Drag (move while holding)
ydotool mousedown 0x40
ydotool mousemove --absolute 1000 500
ydotool mouseup 0x40

# Scroll (button 4=up, 5=down)
ydotool click 0x02   # scroll up
ydotool click 0x04   # scroll down
```

### Python Fallback Mouse Script

When ydotool isn't available, use this Python script with evdev:

```python
# scripts/mouse.py
"""Simulate mouse events via /dev/uinput using evdev."""
import sys
from evdev import UInput, ecodes as e

def create_mouse():
    cap = {e.EV_REL: [e.REL_X, e.REL_Y, e.REL_WHEEL],
           e.EV_KEY: [e.BTN_LEFT, e.BTN_RIGHT, e.BTN_MIDDLE]}
    return UInput(cap, name="hermes-virtual-mouse")

def move(ui, x, y):
    ui.write(e.EV_REL, e.REL_X, x)
    ui.write(e.EV_REL, e.REL_Y, y)
    ui.syn()

def click(ui, button="left"):
    btn = {"left": e.BTN_LEFT, "right": e.BTN_RIGHT, "middle": e.BTN_MIDDLE}[button]
    ui.write(e.EV_KEY, btn, 1)
    ui.syn()
    ui.write(e.EV_KEY, btn, 0)
    ui.syn()

if __name__ == "__main__":
    ui = create_mouse()
    cmd = sys.argv[1]
    if cmd == "move":
        move(ui, int(sys.argv[2]), int(sys.argv[3]))
    elif cmd == "click":
        click(ui, sys.argv[2] if len(sys.argv) > 2 else "left")
```

Usage:
```bash
python3 scripts/mouse.py move 100 50    # move right 100px, down 50px
python3 scripts/mouse.py click left     # left click
python3 scripts/mouse.py click right    # right click
```

## Common Workflows

### Screenshot + analyze with vision

```bash
# Take screenshot
grim /tmp/hermes-screenshot.png

# Then use vision_analyze on it
```

### Open app + type + screenshot

```bash
# Focus or launch app
wtype -M alt F2      # open launcher (KDE/GNOME)
sleep 0.5
wtype "firefox"
sleep 0.5
wtype -k Return
sleep 2
wtype "https://example.com"
wtype -k Return
sleep 3
grim /tmp/browser.png
```

### Click on screen coordinates

```bash
# Move and click (requires ydotool)
ydotool mousemove --absolute 500 300
ydotool click 0x40
```

## Chrome Extension Automation

See `references/chrome-extension-automation.md` for hard limits when automating Chrome extension installation — especially the `debugger` permission wall that requires manual user approval and cannot be bypassed.

## Pitfalls

- **uinput static device node**: `udevadm trigger` does NOT refresh `/dev/uinput` permissions — it's a kernel-created static node. After adding a udev rule, you MUST run `sudo chmod 660 /dev/uinput && sudo chgrp input /dev/uinput` or reboot. The rule only takes effect on next boot.
- **Wayland security**: wtype/ydotool need `XDG_RUNTIME_DIR` and Wayland socket access. If running from SSH/cron, set `WAYLAND_DISPLAY=wayland-0` and `XDG_RUNTIME_DIR=/run/user/1000`.
- **ydotool daemon**: `ydotoold` must be running for ydotool to work. Start it with `sudo ydotoold &` or as a systemd service.
- **Permissions**: User must be in the `input` group for evdev/uinput access: `sudo usermod -aG input $USER`. Requires logout/login to take effect.
- **grim on headless**: Won't work without a running Wayland compositor. Use `scrot` via Xvfb if headless.
- **Coordinate systems**: Wayland uses logical pixels. On HiDPI, ydotool coordinates may need scaling.
- **Non-interactive sudo**: On systems where sudo requires a TTY for password entry (e.g. default Raspberry Pi OS), helper tools that invoke `sudo` non-interactively will hang. Either configure passwordless sudo for specific commands or run privileged operations manually. Check with `sudo -l 2>&1 | head -3`.