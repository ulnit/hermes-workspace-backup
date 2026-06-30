"""Simulate mouse events via /dev/uinput using evdev.

Usage:
    python3 mouse.py move <dx> <dy>     # relative move
    python3 mouse.py moveabs <x> <y>    # absolute move (requires screen size)
    python3 mouse.py click [left|right|middle]
    python3 mouse.py scroll <up|down> <amount>
    python3 mouse.py drag <dx> <dy>
    python3 mouse.py type <text>        # type text via uinput keyboard

Requires: python3-evdev, user in 'input' group, /dev/uinput accessible.
"""

import sys
import time

try:
    from evdev import UInput, ecodes as e
except ImportError:
    print("ERROR: python3-evdev not installed. Run: sudo apt-get install python3-evdev")
    sys.exit(1)

SCREEN_W = 1920   # override with --screen WxH
SCREEN_H = 1080


def create_mouse():
    """Create a virtual mouse device."""
    cap = {
        e.EV_REL: [e.REL_X, e.REL_Y, e.REL_WHEEL, e.REL_HWHEEL],
        e.EV_KEY: [e.BTN_LEFT, e.BTN_RIGHT, e.BTN_MIDDLE],
    }
    return UInput(cap, name="hermes-virtual-mouse", version=0x3)


def create_keyboard():
    """Create a virtual keyboard device."""
    keys = list(range(e.KEY_ESC, e.KEY_MAX))
    cap = {e.EV_KEY: keys}
    return UInput(cap, name="hermes-virtual-kbd", version=0x3)


def move(ui, dx, dy):
    ui.write(e.EV_REL, e.REL_X, int(dx))
    ui.write(e.EV_REL, e.REL_Y, int(dy))
    ui.syn()


def click(ui, button="left"):
    btn_map = {"left": e.BTN_LEFT, "right": e.BTN_RIGHT, "middle": e.BTN_MIDDLE}
    btn = btn_map.get(button, e.BTN_LEFT)
    ui.write(e.EV_KEY, btn, 1)
    ui.syn()
    time.sleep(0.05)
    ui.write(e.EV_KEY, btn, 0)
    ui.syn()


def scroll(ui, direction, amount=1):
    val = amount if direction == "down" else -amount
    ui.write(e.EV_REL, e.REL_WHEEL, val)
    ui.syn()


def drag(ui, dx, dy):
    ui.write(e.EV_KEY, e.BTN_LEFT, 1)
    ui.syn()
    time.sleep(0.05)
    ui.write(e.EV_REL, e.REL_X, int(dx))
    ui.write(e.EV_REL, e.REL_Y, int(dy))
    ui.syn()
    time.sleep(0.05)
    ui.write(e.EV_KEY, e.BTN_LEFT, 0)
    ui.syn()


# Simple key name lookup
KEY_MAP = {
    "return": e.KEY_ENTER, "enter": e.KEY_ENTER,
    "space": e.KEY_SPACE, "tab": e.KEY_TAB,
    "escape": e.KEY_ESC, "esc": e.KEY_ESC,
    "backspace": e.KEY_BACKSPACE,
    "up": e.KEY_UP, "down": e.KEY_DOWN,
    "left": e.KEY_LEFT, "right": e.KEY_RIGHT,
    "ctrl": e.KEY_LEFTCTRL, "alt": e.KEY_LEFTALT,
    "shift": e.KEY_LEFTSHIFT, "super": e.KEY_LEFTMETA,
}


def type_text(kbd, text):
    """Type a string character by character via uinput keyboard."""
    for ch in text:
        # Find keycode from character (simple ASCII)
        code = ord(ch.lower())
        if 97 <= code <= 122:  # a-z
            key = getattr(e, f"KEY_{ch.upper()}", None)
        elif 48 <= code <= 57:  # 0-9
            key = getattr(e, f"KEY_{code - 48 + 1}_") if False else getattr(e, f"KEY_{ch}", None)
        else:
            key = {
                " ": e.KEY_SPACE, ".": e.KEY_DOT, ",": e.KEY_COMMA,
                "/": e.KEY_SLASH, "\\": e.KEY_BACKSLASH,
                "-": e.KEY_MINUS, "=": e.KEY_EQUAL,
                ";": e.KEY_SEMICOLON, "'": e.KEY_APOSTROPHE,
                "[": e.KEY_LEFTBRACE, "]": e.KEY_RIGHTBRACE,
                "\n": e.KEY_ENTER, "\t": e.KEY_TAB,
            }.get(ch)
        if key:
            # Shift for uppercase
            if ch.isupper():
                kbd.write(e.EV_KEY, e.KEY_LEFTSHIFT, 1)
                kbd.syn()
            kbd.write(e.EV_KEY, key, 1)
            kbd.syn()
            kbd.write(e.EV_KEY, key, 0)
            kbd.syn()
            if ch.isupper():
                kbd.write(e.EV_KEY, e.KEY_LEFTSHIFT, 0)
                kbd.syn()
            time.sleep(0.02)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)

    cmd = sys.argv[1]

    if cmd == "type":
        kbd = create_keyboard()
        type_text(kbd, sys.argv[2] if len(sys.argv) > 2 else "")
        print(f"Typed: {sys.argv[2][:50]}...")
    else:
        ui = create_mouse()
        if cmd == "move":
            move(ui, sys.argv[2], sys.argv[3])
            print(f"Moved: ({sys.argv[2]}, {sys.argv[3]})")
        elif cmd == "click":
            click(ui, sys.argv[2] if len(sys.argv) > 2 else "left")
            print(f"Clicked: {sys.argv[2] if len(sys.argv) > 2 else 'left'}")
        elif cmd == "scroll":
            scroll(ui, sys.argv[2] if len(sys.argv) > 2 else "down",
                   int(sys.argv[3]) if len(sys.argv) > 3 else 1)
            print(f"Scrolled: {sys.argv[2] if len(sys.argv) > 2 else 'down'}")
        elif cmd == "drag":
            drag(ui, sys.argv[2], sys.argv[3])
            print(f"Dragged: ({sys.argv[2]}, {sys.argv[3]})")
        else:
            print(f"Unknown command: {cmd}")