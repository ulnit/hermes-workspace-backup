---
name: vnc-remote-desktop
description: Set up VNC remote desktop access on Linux (Raspberry Pi / Wayland). Install, configure, and run wayvnc or RealVNC as a systemd service.
version: 1.0.0
triggers:
  - User wants to set up VNC or remote desktop
  - User needs to access the Pi desktop remotely
  - User mentions "vnc server" or "远程桌面" or "VNC"
---

# VNC Remote Desktop

Set up VNC server on Raspberry Pi (Wayland) for remote desktop access.

## Raspberry Pi: wayvnc (Wayland-native)

Raspberry Pi OS comes with wayvnc pre-installed. It is already running via `rpi-connect-wayvnc.service` but only on a Unix socket for Raspberry Pi Connect. For direct VNC client access, start a TCP listener.

### Quick Setup (no password, home network)

```bash
# Create config
mkdir -p ~/.config/wayvnc
cat > ~/.config/wayvnc/config << 'EOF'
address=0.0.0.0
port=5900
EOF

# Start
XDG_RUNTIME_DIR=/run/user/1000 WAYLAND_DISPLAY=wayland-0 wayvnc -C ~/.config/wayvnc/config
```

### Systemd Service (auto-start)

```bash
cat > ~/.config/systemd/user/wayvnc.service << 'EOF'
[Unit]
Description=WayVNC server
After=graphical-session.target
PartOf=graphical-session.target

[Service]
ExecStart=/usr/bin/wayvnc -C %h/.config/wayvnc/config
ExecStop=/usr/bin/killall wayvnc
Restart=on-failure
RestartSec=5
Environment=XDG_RUNTIME_DIR=/run/user/1000
Environment=WAYLAND_DISPLAY=wayland-0

[Install]
WantedBy=graphical-session.target
EOF

systemctl --user daemon-reload
systemctl --user enable --now wayvnc.service
```

### Enable Boot-Time Auto-Start (linger)

The `WantedBy=graphical-session.target` only activates when the user logs in graphically. For the service to start at boot (before login), enable linger:

```bash
loginctl enable-linger
```

Verify: `loginctl show-user $USER | grep Linger` → `Linger=yes`

Without linger, `wayvnc.service` won't start until the user logs into the desktop session.

### Verify

```bash
systemctl --user is-enabled wayvnc.service  # should be "enabled"
ss -tlnp | grep 5900                        # LISTEN 0.0.0.0:5900
loginctl show-user $USER | grep Linger      # Linger=yes
```

Connect with any VNC client (RealVNC Viewer, TigerVNC, TightVNC) to `192.168.x.x:5900`.

## Pitfalls

### wayvnc 0.9.1 authentication

wayvnc 0.9.1 PAM auth requires BOTH `username` AND `password` in the config file. Setting only `enable_auth=true` causes:

```
ERROR: Authentication enabled, but missing username
ERROR: Authentication enabled, but missing password
```

For home networks, omit auth entirely (no `enable_auth` line in config). For exposed networks, use SSH tunneling instead.

### Port conflict with rpi-connect

The system `rpi-connect-wayvnc.service` uses a Unix socket, not TCP. It will not conflict with a TCP listener on port 5900.

### Multiple wayvnc processes

If `rpi-connect-wayvnc` is already running (PID shows in `pgrep wayvnc`), it is on a Unix socket — safe to start a second instance on TCP port 5900.

### RealVNC alternative

RealVNC is also installed on Pi (`realvnc-vnc-server`). Use `vncserver-x11` for X11 apps or `vncserver-virtual` for virtual desktop. Prefer wayvnc for Wayland — it is native and lighter.