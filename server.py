from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, Dict
from datetime import datetime

app = FastAPI(title="FocusGuard Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

MAX_EV = 200
ag = {}

def get_ag(n: str) -> dict:
    if n not in ag:
        ag[n] = {
            "name": n,
            "last_seen": None,
            "status": "offline",
            "current_window": "",
            "warning_count": 0,
            "events": [],
        }
    return ag[n]


class EvIn(BaseModel):
    agent: str
    type: str
    window: str
    timestamp: str
    screenshot: Optional[str] = ""


@app.post("/api/event")
async def rec_ev(ev: EvIn):
    a = get_ag(ev.agent)
    a["last_seen"] = ev.timestamp
    a["current_window"] = ev.window

    if ev.type in ("ok", "warning"):
        a["status"] = ev.type
    elif ev.type == "heartbeat":
        a["status"] = "ok"

    if ev.type == "warning":
        a["warning_count"] += 1

    rec = {
        "type": ev.type,
        "window": ev.window,
        "timestamp": ev.timestamp,
        "screenshot": ev.screenshot,
    }

    a["events"].insert(0, rec)

    if len(a["events"]) > MAX_EV:
        a["events"].pop()

    return {"status": "ok"}


@app.get("/api/agents")
async def ls_ag():
    r = []

    for n, a in ag.items():
        off = False

        if a["last_seen"]:
            try:
                last = datetime.fromisoformat(a["last_seen"].replace("Z", ""))
                if (datetime.utcnow() - last).total_seconds() > 30:
                    off = True
            except:
                pass

        r.append({
            "name": n,
            "status": "offline" if off else a["status"],
            "current_window": a["current_window"],
            "last_seen": a["last_seen"],
            "warning_count": a["warning_count"],
        })

    return r


@app.get("/api/agents/{n}/events")
async def ag_ev(n: str, limit: int = 50):
    if n not in ag:
        raise HTTPException(status_code=404, detail="Agent not found")

    ev = ag[n]["events"][:limit]

    return [{k: v for k, v in e.items() if k != "screenshot"} for e in ev]


@app.get("/api/agents/{n}/events/{i}/screenshot")
async def ev_ss(n: str, i: int):
    if n not in ag:
        raise HTTPException(status_code=404, detail="Agent not found")

    ev = ag[n]["events"]

    if i >= len(ev):
        raise HTTPException(status_code=404, detail="Event not found")

    return {"screenshot": ev[i].get("screenshot", "")}


@app.get("/api/stats")
async def glb_st():
    tot = len(ag)
    on = sum(1 for a in ag.values() if a["status"] != "offline")
    wrn = sum(a["warning_count"] for a in ag.values())

    return {
        "total_agents": tot,
        "online": on,
        "warnings_today": wrn,
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("server:app", host="0.0.0.0", port=5050, reload=True)