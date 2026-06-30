# Pi Memory Symptoms: OpenCLI + Chromium

## System State When It Fails

```
Mem:           905Mi       717Mi        78Mi  (available: 188Mi)
Swap:          904Mi       640Mi       264Mi
```

Top processes: Hermes gateway (~160MB), Chromium renderer (~175MB), wayvnc, labwc, pcmanfm.

## Error Patterns

### All opencli commands time out when Chromium is running

```
$ opencli daemon status
[Command timed out after 10s]

$ opencli xiaohongshu whoami
[Command timed out after 30s]

$ opencli reddit whoami
[Command timed out after 25s]

$ opencli doctor
[Command timed out after 15s]
```

### agent-reach doctor times out

```
$ agent-reach doctor
[Command timed out after 45s]
```

Doctor probes all channels sequentially; when it hits OpenCLI channels, it hangs.

### Daemon itself stays pingable

```
$ curl -s http://localhost:19825/ping
{"ok":true}
```

The Node.js daemon survives, but the CLI can't establish a session to it because the system is thrashing.

## Recovery

```bash
pkill chromium          # Free 200-300MB
sleep 5
~/.hermes/node/bin/opencli daemon restart
```