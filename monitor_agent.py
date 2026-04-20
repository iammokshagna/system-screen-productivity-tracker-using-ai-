#!/usr/bin/env python3

import time
import sys
import socket
import platform
import threading
import subprocess
import json
import urllib.request
import base64
from datetime import datetime

SRV = "http://127.0.0.1:5050"
AG_NAME = socket.gethostname()
CHK = 10
ALW = ["code", "visual studio", "vscode"]

def get_win() -> str:
    sys_n = platform.system()
    try:
        if sys_n == "Windows":
            import ctypes
            h = ctypes.windll.user32.GetForegroundWindow()
            l = ctypes.windll.user32.GetWindowTextLengthW(h)
            b = ctypes.create_unicode_buffer(l + 1)
            ctypes.windll.user32.GetWindowTextW(h, b, l + 1)
            return b.value

        elif sys_n == "Darwin":
            sc = 'tell application "System Events" to get name of first application process whose frontmost is true'
            r = subprocess.run(["osascript", "-e", sc], capture_output=True, text=True)
            return r.stdout.strip()

        elif sys_n == "Linux":
            r = subprocess.run(["xdotool", "getactivewindow", "getwindowname"], capture_output=True, text=True)
            if r.returncode == 0:
                return r.stdout.strip()
            r = subprocess.run(["wmctrl", "-l"], capture_output=True, text=True)
            return r.stdout.split("\n")[0] if r.stdout else "Unknown"
    except Exception as e:
        return f"Error:{e}"
    return "Unknown"


def is_ok(t: str) -> bool:
    l = t.lower()
    return any(a in l for a in ALW)


def sh_pop(t: str):
    msg = f"⚠️ FocusGuard\n\n\"{t}\"\n\nSwitch to VS Code"
    sys_n = platform.system()
    try:
        if sys_n == "Windows":
            import ctypes
            ctypes.windll.user32.MessageBoxW(0, msg, "FocusGuard", 0x30)

        elif sys_n == "Darwin":
            subprocess.run(["osascript", "-e",
                f'display dialog "{msg}" with title "FocusGuard" buttons {{"OK"}} default button "OK" with icon caution'])

        elif sys_n == "Linux":
            try:
                subprocess.Popen(["zenity", "--warning", "--title=FocusGuard", f"--text={msg}", "--timeout=8"])
            except FileNotFoundError:
                subprocess.Popen(["notify-send", "-u", "critical", "FocusGuard", msg])
    except Exception as e:
        print(f"[pop err] {e}")


def ss_b64() -> str:
    try:
        import importlib, io
        pil = importlib.import_module("PIL.ImageGrab")
        img = pil.grab()
        b = io.BytesIO()
        img.save(b, format="PNG")
        return base64.b64encode(b.getvalue()).decode()
    except Exception:
        return ""


def rep(ev: str, win: str, shot: str = ""):
    p = json.dumps({
        "agent": AG_NAME,
        "type": ev,
        "window": win,
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "screenshot": shot,
    }).encode("utf-8")

    try:
        req = urllib.request.Request(
            f"{SRV}/api/event",
            data=p,
            headers={"Content-Type": "application/json"},
            method="POST"
        )
        with urllib.request.urlopen(req, timeout=5):
            pass
    except Exception as e:
        print(f"[srv err] {e}")


def run():
    print(f"[Agent] {AG_NAME} @ {SRV}")
    print(f"chk:{CHK}s | alw:{ALW}")

    rep("heartbeat", "start")

    while True:
        t = get_win()
        ok = is_ok(t)
        ev = "ok" if ok else "warning"

        print(f"[{datetime.now().strftime('%H:%M:%S')}] {ev} — {t}")

        if not ok:
            threading.Thread(target=sh_pop, args=(t,), daemon=True).start()

        shot = ss_b64() if not ok else ""
        rep(ev, t, shot)

        time.sleep(CHK)


if __name__ == "__main__":
    run()