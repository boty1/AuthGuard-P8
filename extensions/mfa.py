import pyotp
import json
import time
import threading
from pathlib import Path
import os

STATE = Path(__file__).with_name("mfa_state.json")
lock = threading.Lock()

def load_state():
    if not STATE.exists():
        state = {
            "secret": pyotp.random_base32(),
            "last_step": -1
        }
        fd = os.open(STATE, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        with os.fdopen(fd, "w") as f:
            json.dump(state, f)

    with STATE.open() as f:
        return json.load(f)

def verify_code(code):
    with lock:
        state = load_state()
        now = int(time.time())
        step = now // 30

        if step <= state["last_step"]:
            return False

        if not pyotp.TOTP(state["secret"]).verify(str(code), for_time=now):
            return False

        state["last_step"] = step
        with STATE.open("w") as f:
            json.dump(state, f)
        return True

if __name__ == "__main__":
    print("Authenticator setup key:")
    print(load_state()["secret"])
