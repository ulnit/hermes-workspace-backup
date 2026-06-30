---
name: qq-email
description: QQ Mail (QQ邮箱) SMTP/IMAP configuration, authorization codes, and common pitfalls. Use whenever sending email from @qq.com addresses via CLI or scripts.
---

# QQ Mail Configuration

QQ Mail requires special setup for programmatic email access. The regular QQ account password does NOT work for SMTP/IMAP — you must generate an authorization code (授权码).

## SMTP Settings

| Setting | Value |
|---------|-------|
| Server | `smtp.qq.com` |
| Port (SSL) | 465 |
| Port (STARTTLS) | 587 |
| Username | Full QQ email address (e.g., `363698476@qq.com`) |
| Password | **Authorization code** (授权码), NOT the QQ account password |

## IMAP Settings

| Setting | Value |
|---------|-------|
| Server | `imap.qq.com` |
| Port (SSL) | 993 |
| Username | Full QQ email address |
| Password | **Authorization code** (授权码) |

## Getting the Authorization Code

1. Log in to QQ Mail web interface: https://mail.qq.com
2. Go to Settings (设置) → Account (账户)
3. Under POP3/IMAP/SMTP service section, enable the service you need
4. Click "Generate authorization code" (生成授权码)
5. QQ will send an SMS verification to the bound phone number
6. Copy the 16-character authorization code — this is your SMTP/IMAP password

## Pitfalls

- **Regular password fails**: `535 Login fail. Account is abnormal, service is not open, password is incorrect...` — this always means you're using the account password instead of an authorization code, OR the SMTP/IMAP service isn't enabled.
- **IPv4 preferred**: QQ SMTP sometimes has issues with IPv6 from Python's smtplib. Force IPv4 if connection closes unexpectedly.
- **TLS verification**: Use `ssl.create_default_context()` with `server_hostname="smtp.qq.com"` for TLS.
- **Connection succeeds but auth fails**: The typical pattern — TLS handshake works fine, EHLO returns AUTH LOGIN PLAIN, but AUTH LOGIN fails with 535. This confirms the authorization code is missing/wrong.
- **`cmd()` function `.encode()` crash**: When wrapping SMTP commands, if the function unconditionally calls `.encode()` on its argument, passing raw bytes (like `b'EHLO localhost'`) will raise `AttributeError: 'bytes' object has no attribute 'encode'`. Fix: check `isinstance(data, bytes)` before encoding.
- **Header ordering matters**: MIME headers (`Content-Type`, etc.) must appear BEFORE the blank-line separator between headers and body. Placing them after the blank line causes them to render as visible text in the email body.

## Python SMTP — Raw Socket (reliable, works on Raspberry Pi)

`smtplib.SMTP_SSL` frequently fails on Raspberry Pi / ARM with `SMTPServerDisconnected: Connection unexpectedly closed` even when `nc -zv smtp.qq.com 465` succeeds. Use raw sockets instead — this pattern works every time.

```python
import socket, ssl, base64

sender = "363698476@qq.com"
auth_code = "YOUR_16_CHAR_AUTH_CODE"

def cmd(ssock, data_bytes):
    """Send command and read response."""
    ssock.send(data_bytes + b"\r\n")
    return ssock.recv(4096).decode().strip()

def send_email(to_email, subject, body):
    # Connect with raw socket + wrap SSL
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(30)
    sock.connect(("183.47.101.192", 465))  # IPv4 — more reliable
    ctx = ssl.create_default_context()
    ssock = ctx.wrap_socket(sock, server_hostname="smtp.qq.com")

    # Banner
    ssock.recv(4096)

    # AUTH LOGIN flow
    cmd(ssock, b"EHLO localhost")
    cmd(ssock, b"AUTH LOGIN")
    cmd(ssock, base64.b64encode(sender.encode()))      # username base64
    resp = cmd(ssock, base64.b64encode(auth_code.encode()))  # auth code base64
    if "235" not in resp:
        raise Exception(f"Auth failed: {resp}")

    # MAIL FROM / RCPT TO
    cmd(ssock, f"MAIL FROM:<{sender}>".encode())
    rcpt = cmd(ssock, f"RCPT TO:<{to_email}>".encode())
    if "250" not in rcpt:
        raise Exception(f"Recipient rejected: {rcpt}")

    # DATA phase — must end with \r\n.\r\n
    # CRITICAL: All headers MUST come before the blank-line separator.
    # Placing MIME headers after a blank line puts them in the email body
    # and they'll appear as visible text in the recipient's message.
    cmd(ssock, b"DATA")  # expect 354
    msg_lines = [
        f"From: {sender}",
        f"To: {to_email}",
        f"Subject: {subject}",
        "MIME-Version: 1.0",
        "Content-Type: text/plain; charset=utf-8",
        "Content-Transfer-Encoding: 8bit",
        "",  # blank line separator — everything after this IS the body
    ] + body.split("\n")
    for line in msg_lines:
        if line.startswith("."):  # dot-stuffing: SMTP escapes leading dots
            ssock.send(b"." + line.encode() + b"\r\n")
        else:
            ssock.send(line.encode() + b"\r\n")
    ssock.send(b".\r\n")  # end of DATA
    ssock.recv(4096)       # read 250 OK: queued as...

    cmd(ssock, b"QUIT")
    ssock.close()

# Usage:
send_email("support@stripe.com", "Subject line", "Email body text")
```

### Python SMTP — smtplib (works on x86, unreliable on ARM/Pi)

```python
import smtplib, ssl

sender = "363698476@qq.com"
auth_code = "YOUR_16_CHAR_CODE"

ctx = ssl.create_default_context()
server = smtplib.SMTP_SSL("smtp.qq.com", 465, context=ctx, timeout=30)
server.login(sender, auth_code)
server.send_message(msg)
server.quit()
```

## Himalaya Config

When configuring himalaya for QQ mail, use the authorization code in the `backend.auth.cmd` or directly:

```toml
[accounts.qq]
email = "363698476@qq.com"
display-name = "Your Name"
default = true

backend.type = "imap"
backend.host = "imap.qq.com"
backend.port = 993
backend.encryption.type = "tls"
backend.login = "363698476@qq.com"
backend.auth.type = "password"
backend.auth.cmd = "pass show email/qq"  # store auth code in pass

message.send.backend.type = "smtp"
message.send.backend.host = "smtp.qq.com"
message.send.backend.port = 465
message.send.backend.encryption.type = "tls"
message.send.backend.login = "363698476@qq.com"
message.send.backend.auth.type = "password"
message.send.backend.auth.cmd = "pass show email/qq"
```