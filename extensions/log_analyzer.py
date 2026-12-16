import json
import time
from collections import defaultdict, Counter
from pathlib import Path
from flask import request, jsonify

LOG = Path(__file__).with_name("security_events.jsonl")

def analyze():
    pairs = Counter()
    by_ip = defaultdict(set)
    by_user = defaultdict(set)
    events = []

    if LOG.exists():
        for line in LOG.read_text().splitlines():
            try:
                event = json.loads(line)
                if time.time() - event["time"] <= 60:
                    events.append(event)
            except (ValueError, KeyError):
                continue

    for event in events:
        if event["status"] != 401:
            continue

        ip = event["ip"]
        user = event["username"]

        pairs[(ip, user)] += 1
        by_ip[ip].add(user)
        by_user[user].add(ip)

    alerts = []

    for (ip, user), count in pairs.items():
        if count >= 3:
            alerts.append({
                "type": "Single-account guessing",
                "ip": ip,
                "username": user,
                "count": count
            })

    for ip, users in by_ip.items():
        if len(users) >= 3:
            alerts.append({
                "type": "Password spraying",
                "ip": ip,
                "accounts": sorted(users)
            })

    for user, ips in by_user.items():
        if len(ips) >= 3:
            alerts.append({
                "type": "Distributed attempts",
                "username": user,
                "ips": sorted(ips)
            })

    return alerts

def install_analyzer(app):
    @app.after_request
    def record_event(response):
        if request.path == "/login" and request.method == "POST":
            data = request.get_json(silent=True)
            if isinstance(data, dict):
                event = {
                    "time": time.time(),
                    "ip": request.remote_addr,
                    "username": str(data.get("username", ""))[:80],
                    "status": response.status_code
                }
                with LOG.open("a") as f:
                    f.write(json.dumps(event) + "\n")
        return response

    @app.get("/api/lab/patterns")
    def patterns():
        return jsonify(analyze())

if __name__ == "__main__":
    print(json.dumps(analyze(), indent=2))
