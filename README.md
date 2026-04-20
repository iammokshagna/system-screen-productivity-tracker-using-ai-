# FocusGuard — Productivity Monitor System

A complete system to monitor VS Code focus across multiple computers,
with real-time warnings and a central dashboard.

---

## Architecture

```
[Computer 1]  monitor_agent.py  ──┐
[Computer 2]  monitor_agent.py  ──┤──▶  server.py (FastAPI)  ◀──  index.html (Dashboard)
[Computer 3]  monitor_agent.py  ──┘
```

---

## Files

| File | Purpose |
|------|---------|
| `agent/monitor_agent.py` | Runs on each monitored machine |
| `server/server.py` | Central backend (one server) |
| `dashboard/index.html` | Web dashboard (open in any browser) |

---

## Setup

### 1. Server (run once, on any machine or VM)

```bash
pip install fastapi uvicorn
python server.py
# Runs on http://0.0.0.0:5050
```

### 2. Desktop Agent (run on EACH monitored machine)

**Edit `monitor_agent.py` before running:**
```python
SERVER_URL  = "http://YOUR_SERVER_IP:5050"   # ← change this
AGENT_NAME  = "PC-Lab-01"                    # ← optional custom name
CHECK_EVERY = 10                             # ← seconds between checks
```

**Install dependencies:**

Linux:
```bash
pip install pillow          # for screenshots (optional)
sudo apt install xdotool    # for window detection
python monitor_agent.py
```

Windows:
```bash
# No extra deps needed (uses ctypes built-in)
pip install pillow          # optional screenshots
python monitor_agent.py
```

macOS:
```bash
pip install pillow          # optional screenshots
python monitor_agent.py
# Grant Accessibility permissions when prompted
```

### 3. Dashboard

Just open `dashboard/index.html` in a browser.
Set the server URL to `http://YOUR_SERVER_IP:5050` and click CONNECT.

---

## How It Works

1. Each agent checks the active window every 10 seconds
2. If the window title doesn't contain "code" / "visual studio" / "vscode":
   - A native OS popup appears on that machine
   - A warning event is POSTed to the server
   - The dashboard shows a warning popup with optional screenshot
3. The dashboard polls the server every 4 seconds for live updates

---

## Customizing Allowed Apps

In `monitor_agent.py`, edit the `ALLOWED_APPS` list:

```python
ALLOWED_APPS = [
    "code",
    "visual studio",
    "vscode",
    "terminal",     # allow terminal too
    "chrome",       # allow browser (docs)
]
```

---

## Running as Background Service

**Linux (systemd):**
```ini
[Unit]
Description=FocusGuard Agent

[Service]
ExecStart=/usr/bin/python3 /opt/focusguard/monitor_agent.py
Restart=always

[Install]
WantedBy=default.target
```

**Windows (Task Scheduler):**
Create a task that runs `python monitor_agent.py` at login.

---

## API Endpoints (server)

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/event` | Agent reports an event |
| GET | `/api/agents` | List all agents + status |
| GET | `/api/agents/{name}/events` | Event log for one agent |
| GET | `/api/agents/{name}/events/{n}/screenshot` | Screenshot for event |
| GET | `/api/stats` | Global stats |
