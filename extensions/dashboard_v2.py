"""Optional local UI for the original bruteforce-defense-lab by Pratima Narang.
Run from the existing repo using its virtual environment: python3 dashboard_v2.py
Original app.py and users.py stay unchanged. This is an educational demo, not
a production authentication or monitoring system. The UI contribution was AI-assisted.
"""
from collections import Counter, deque
from datetime import datetime
from pathlib import Path
import os
import re

from flask import jsonify, render_template_string

ROOT = Path(__file__).resolve().parent
if not (ROOT / "app.py").is_file() or not (ROOT / "users.py").is_file():
    raise SystemExit("Copy dashboard_v2.py into the existing bruteforce-defense-lab folder first.")

os.chdir(ROOT)
from app import app  # reuse the original Flask app and /login endpoint
from users import users, MAX_ATTEMPTS

LOG_LINE = re.compile(r"^\[([^\]]+)\]\s+(.*)$")


def read_events():
    events = deque(maxlen=100)
    counts = Counter()
    path = ROOT / "logs.txt"
    with path.open("r", encoding="utf-8", errors="replace") if path.exists() else open(os.devnull, encoding="utf-8") as stream:
        for line in stream:
            match = LOG_LINE.match(line.rstrip("\r\n"))
            if not match:
                continue
            stamp, message = match.groups()
            if message.startswith("FAILED login "):
                kind = "failed"
            elif message.startswith("ACCOUNT LOCKED:"):
                kind = "lock"
            elif message.startswith("LOCKED account login attempt:"):
                kind = "blocked"
            elif message.startswith("SUCCESS login:"):
                kind = "success"
            elif message.startswith("Unknown user attempt:"):
                kind = "unknown"
            else:
                kind = "other"
            counts[kind] += 1
            events.append({"time": stamp, "message": message, "kind": kind})
    proxy_events = deque(maxlen=100)
    nginx_path = ROOT / "nginx-access.log"
    if nginx_path.exists():
        with nginx_path.open("r", encoding="utf-8", errors="replace") as stream:
            for line in stream:
                match = re.match(r'^([^ ]+) ([^ ]+) "POST /login HTTP/[^"]+" 429 limit=REJECTED\s*$', line)
                if not match:
                    continue
                stamp, ip = match.groups()
                counts["rate_limited"] += 1
                proxy_events.append({"time": stamp, "message": f"Nginx rejected login request from {ip} (HTTP 429)", "kind": "rate_limited"})

    def sort_time(event):
        try:
            return datetime.fromisoformat(event["time"]).timestamp()
        except (ValueError, OverflowError, OSError):
            return 0

    # Each log is ordered by append time; merge the two recent windows.
    combined = sorted([*events, *proxy_events], key=sort_time, reverse=True)
    return combined[:100], counts


@app.get("/api/lab/status")
def lab_status():
    events, counts = read_events()
    response = jsonify({
        "accounts": [
            {"username": username, "attempts": user["failed_attempts"], "locked": user["locked"]}
            for username, user in users.items()
        ],
        "max_attempts": MAX_ATTEMPTS,
        "counts": {kind: counts[kind] for kind in ("failed", "lock", "blocked", "success", "unknown", "rate_limited")},
        "events": events,
        "nginx_log_found": (ROOT / "nginx-access.log").is_file(),
        "updated_at": datetime.now().strftime("%H:%M:%S"),
    })
    response.headers["Cache-Control"] = "no-store"
    return response


PAGE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>AuthGuard · Defense Lab</title>
<style>
:root{color-scheme:dark;--bg:#0b1018;--panel:#111a28;--panel2:#152131;--edge:#283548;--text:#e8eff8;--muted:#94a7be;--cyan:#63e4d0;--green:#65e6aa;--red:#ff858c;--amber:#f4bf75;--mono:ui-monospace,SFMono-Regular,Consolas,monospace}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--text);font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;line-height:1.45;min-height:100vh}
header{border-bottom:1px solid var(--edge);background:#101824}
.head{max-width:1400px;padding:17px 32px;margin:auto;display:flex;justify-content:space-between;align-items:center;gap:18px}
.brand{display:flex;align-items:center;gap:13px}.mark{width:39px;height:39px;background:#193e44;border:1px solid #2a6965;border-radius:12px;color:var(--cyan);display:grid;place-items:center;font-weight:800;letter-spacing:-1px;font-size:21px}.brand b{font-size:19px;letter-spacing:-.6px}.brand small{display:block;color:var(--muted);font-size:11px}
.live{display:flex;gap:9px;align-items:center;font:12px var(--mono);color:var(--green);white-space:nowrap}.dot{width:8px;height:8px;border-radius:50%;background:currentColor;box-shadow:0 0 9px currentColor}.offline{color:var(--amber)}
main{max-width:1400px;margin:auto;padding:33px 32px 20px}
.intro{display:flex;justify-content:space-between;align-items:end;gap:12px;margin-bottom:24px}.eyebrow{color:var(--cyan);font:11px var(--mono);letter-spacing:1.5px;text-transform:uppercase;margin:0 0 9px}h1{font-size:clamp(28px,3vw,40px);letter-spacing:-1.5px;margin:0;font-weight:720;line-height:1.13}.sub{color:var(--muted);margin:8px 0 0;font-size:14px}.local{color:var(--muted);font:12px var(--mono);border:1px solid var(--edge);padding:9px 12px;border-radius:8px;white-space:nowrap}
.metrics{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:14px;margin-bottom:18px}
.metric{padding:18px 20px 17px;border:1px solid var(--edge);border-radius:13px;background:var(--panel);min-width:0}.metric-label{color:var(--muted);font-size:13px;margin-bottom:13px}.number{font:700 33px/1.1 var(--mono);letter-spacing:-1.5px}.number.red{color:var(--red)}.number.amber{color:var(--amber)}.number.green{color:var(--green)}.metric small{display:block;font-size:11px;color:var(--muted);margin-top:7px}
.top-grid{display:grid;grid-template-columns:minmax(0,1.15fr) minmax(0,1fr);gap:18px;margin-bottom:18px}
.panel{background:var(--panel);border:1px solid var(--edge);border-radius:14px;padding:24px;min-width:0}.panel-head{display:flex;justify-content:space-between;align-items:center;gap:12px;margin-bottom:19px}.panel h2{font-size:17px;margin:0;letter-spacing:-.35px}.muted{color:var(--muted);font-size:13px}.pill{padding:5px 9px;border-radius:6px;font:11px var(--mono);white-space:nowrap;border:1px solid #345052;background:#193134;color:var(--cyan)}
.account{padding:17px;background:#0d1520;border:1px solid var(--edge);border-radius:11px;margin-bottom:12px}.account:last-child{margin-bottom:0}.account-top{display:flex;align-items:center;justify-content:space-between;gap:10px}.user{display:flex;align-items:center;gap:10px;min-width:0}.avatar{width:33px;height:33px;border-radius:8px;display:grid;place-items:center;background:#26364a;color:#bdd4ea;font-weight:bold}.uname{font:600 14px var(--mono);overflow-wrap:anywhere}.state{font:11px var(--mono);display:inline-flex;align-items:center;gap:6px;color:var(--green)}.state.locked{color:var(--red)}.progress-info{display:flex;justify-content:space-between;font-size:12px;color:var(--muted);margin:16px 0 7px;gap:10px}.progress-info b{font-family:var(--mono);color:var(--text)}.track{display:flex;gap:5px}.segment{height:9px;flex:1;background:#273547;border-radius:4px}.segment.filled{background:var(--amber)}.locked-track .filled{background:var(--red)}
.note{font-size:12px;line-height:1.6;color:var(--muted);padding-top:13px;margin:0}.form-row{display:grid;grid-template-columns:1fr 1fr;gap:12px}label{display:block;font-size:12px;font-weight:600;color:#c2d0e1;margin-bottom:7px}input{width:100%;background:#0c1420;border:1px solid #34445a;border-radius:8px;padding:11px 12px;color:var(--text);font:14px var(--mono);outline:none;min-width:0}input:focus{border-color:var(--cyan);box-shadow:0 0 0 2px #63e4d026}input::placeholder{color:#6f829a}.pw-wrap{position:relative}.pw-wrap input{padding-right:57px}.show{position:absolute;right:7px;top:5px;border:0;background:transparent;color:var(--muted);cursor:pointer;font-size:11px;padding:8px}.primary{margin-top:14px;width:100%;border:0;padding:12px;background:var(--cyan);font-size:14px;font-weight:750;color:#08211f;border-radius:8px;cursor:pointer}.primary:hover{background:#8ef3e4}.primary:disabled{opacity:.6;cursor:wait}.feedback{margin-top:13px;background:#0c1420;border:1px solid var(--edge);border-radius:8px;padding:12px;color:var(--muted);font-size:13px;min-height:46px;overflow-wrap:anywhere}.feedback.good{color:var(--green);border-color:#275c49;background:#123025}.feedback.bad{color:var(--red);border-color:#60363f;background:#301d29}.feedback.warn{color:var(--amber);border-color:#6e5134;background:#2d2419}
.log-panel{padding:0;overflow:hidden}.log-top{display:flex;justify-content:space-between;align-items:center;padding:20px 24px;gap:14px;flex-wrap:wrap;border-bottom:1px solid var(--edge)}.log-title h2{margin-bottom:4px}.controls{display:flex;gap:9px;align-items:center;flex-wrap:wrap}select,button.secondary{background:#0c1420;border:1px solid #34445a;color:var(--text);border-radius:7px;padding:9px 11px;font-family:inherit;font-size:12px;cursor:pointer}select:focus,button:focus-visible{outline:2px solid var(--cyan);outline-offset:2px}.table-scroll{overflow:auto;max-height:450px}table{width:100%;border-collapse:collapse;min-width:630px;font-size:13px}thead{position:sticky;top:0;background:var(--panel2);z-index:1}th{text-align:left;color:var(--muted);font-size:11px;font-weight:600;letter-spacing:1px;text-transform:uppercase;padding:12px 22px}td{border-top:1px solid #253244;padding:13px 22px;vertical-align:middle}td.time{font:11px var(--mono);white-space:nowrap;color:#a2b5cc}td.event{font:12px var(--mono);overflow-wrap:anywhere;max-width:690px}tbody tr:hover{background:#152131}.tag{font:11px var(--mono);padding:4px 8px;border-radius:5px;white-space:nowrap;display:inline-block;color:var(--muted);background:#253448}.tag-failed,.tag-unknown{color:var(--amber);background:#3a2d1d}.tag-lock,.tag-blocked,.tag-rate_limited{color:var(--red);background:#3b222a}.tag-success{color:var(--green);background:#1b392e}.empty{text-align:center;padding:31px;color:var(--muted)}.log-footer{display:flex;justify-content:space-between;gap:12px;padding:13px 24px;color:var(--muted);font-size:11px;border-top:1px solid var(--edge);flex-wrap:wrap}footer{color:var(--muted);font-size:11px;margin:17px 0 0;text-align:center}footer a{color:var(--muted)}
@media(max-width:850px){.head{padding:14px 17px}main{padding:24px 17px}.local{display:none}.top-grid{grid-template-columns:1fr}.metrics{grid-template-columns:repeat(2,1fr)}.metric{padding:16px}.panel{padding:20px}.log-panel{padding:0}}
@media(max-width:420px){.form-row{grid-template-columns:1fr}.metric-label{font-size:12px}.number{font-size:27px}.live{font-size:10px}.brand small{display:none}.intro{margin-bottom:17px}.log-top,.log-footer{padding:14px 15px}}
</style>
</head>
<body>
<header><div class="head"><div class="brand"><div class="mark" aria-hidden="true">AG</div><div><b>AuthGuard</b><small>BRUTE FORCE DEFENSE LAB</small></div></div><div class="live" id="connection"><span class="dot"></span><span id="connection-text">Connecting…</span></div></div></header>
<main>
<div class="intro"><div><p class="eyebrow">P8 · Cyber Attacks and Defences</p><h1>Authentication security</h1><p class="sub">Monitor login attempts, account lockouts and security events.</p></div><span class="local" id="local-address">127.0.0.1 · Local lab</span></div>
<section class="metrics" aria-label="Security event totals">
 <div class="metric"><div class="metric-label">Failed logins</div><div class="number amber" id="failed">—</div><small>Incorrect passwords</small></div>
 <div class="metric"><div class="metric-label">Flask blocked</div><div class="number red" id="blocked">—</div><small>Attempts on locked accounts</small></div>
 <div class="metric"><div class="metric-label">Nginx rejected</div><div class="number red" id="rate_limited">—</div><small id="nginx-note">HTTP 429 · Rate limiting</small></div>
 <div class="metric"><div class="metric-label">Account lockouts</div><div class="number red" id="lock">—</div><small>Recorded lockout events</small></div>
 <div class="metric"><div class="metric-label">Successful logins</div><div class="number green" id="success">—</div><small>Accepted credentials</small></div>
</section>
<div class="top-grid">
 <section class="panel"><div class="panel-head"><h2>Account protection</h2><span class="pill" id="policy">Loading policy…</span></div><div id="accounts"><p class="muted">Waiting for server…</p></div><p class="note">Current state is stored in memory. Restarting the demo server resets account lockouts, but preserves the event history.</p></section>
 <section class="panel"><div class="panel-head"><h2>Test login</h2><span class="pill">Local only</span></div><form id="login-form">
 <div class="form-row"><div><label for="username">Username</label><input id="username" autocomplete="off" value="admin" required></div><div><label for="password">Password</label><div class="pw-wrap"><input id="password" type="password" autocomplete="off" placeholder="Test password" required><button type="button" id="show" class="show" aria-label="Show password">Show</button></div></div></div>
 <div style="margin-top:12px">
    <label for="otp">Authenticator code</label>
    <input id="otp" inputmode="numeric" maxlength="6"
           placeholder="6-digit code" autocomplete="off">
    </div>
    <button class="primary" id="submit" type="submit">Send login request</button>
 <div id="feedback" class="feedback" role="status" aria-live="polite">Use the lab's test account to check the defensive response.</div>
 </form><p class="note">You can also observe the original local simulation in a second terminal. Only use this lab with test accounts.</p></section>
</div>

<section class="panel" style="margin-bottom:18px">
  <div class="panel-head">
    <h2>Attack Detection</h2>
    <span class="pill">Last 60 seconds</span>
  </div>
  <div id="attack-alerts">Checking events...</div>
</section>
<section class="panel log-panel"><div class="log-top"><div class="log-title"><h2>Security event log</h2><div class="muted">Real events from Flask and Nginx security logs</div></div><div class="controls"><select id="filter" aria-label="Filter security events"><option value="all">All events</option><option value="failed">Failed logins</option><option value="lock">Lockout events</option><option value="blocked">Flask blocked attempts</option><option value="rate_limited">Nginx rate limited</option><option value="success">Successful logins</option><option value="unknown">Unknown users</option><option value="other">Other events</option></select><button id="refresh" type="button" class="secondary">Refresh</button></div></div>
<div class="table-scroll"><table><thead><tr><th scope="col">Timestamp</th><th scope="col">Event type</th><th scope="col">Details</th></tr></thead><tbody id="events"><tr><td colspan="3" class="empty">Loading events…</td></tr></tbody></table></div>
<div class="log-footer"><span id="event-count">Waiting for data</span><span id="updated">Updates every 1 second</span></div></section>
<footer>Educational local lab · Original backend by <a href="https://github.com/cybersighzero/bruteforce-defense-lab">Pratima Narang (cybersighzero)</a> · Not for production</footer>
</main>
<script>
const $ = id => document.getElementById(id);
const labels = {failed:'FAILED',lock:'LOCKOUT',blocked:'FLASK 403',rate_limited:'NGINX 429',success:'SUCCESS',unknown:'UNKNOWN USER',other:'OTHER'};
let events = [], busy = false;
function el(tag, cls, value) {
  const node=document.createElement(tag);
  if(cls) node.className=cls;
  if(value!==undefined) node.textContent=value;
  return node;
}
function renderAccounts(accounts, max) {
  const root=$('accounts'); root.replaceChildren();
  if(!accounts.length){root.append(el('p','muted','No accounts configured.'));return;}
  for(const account of accounts) {
    const card=el('div','account'), top=el('div','account-top'), user=el('div','user');
    user.append(el('span','avatar',(account.username[0]||'?').toUpperCase()),el('span','uname',account.username));
    const state=el('span','state'+(account.locked?' locked':''),account.locked?'● LOCKED':'● ACTIVE');
    top.append(user,state); card.append(top);
    const info=el('div','progress-info'); info.append(el('span','','Failed attempts'),el('b','',account.attempts+' / '+max));card.append(info);
    const track=el('div','track'+(account.locked?' locked-track':''));
    track.setAttribute('aria-label',account.attempts+' failed attempts out of '+max);
    for(let i=0;i<Math.min(max,40);i++){track.append(el('span','segment'+(i<account.attempts?' filled':'')));}
    card.append(track);root.append(card);
  }
}
function renderEvents(){
  const root=$('events'), filter=$('filter').value, filtered=events.filter(e=>filter==='all'||e.kind===filter);
  root.replaceChildren();
  if(!filtered.length){const tr=el('tr'),td=el('td','empty','No matching events yet.');td.colSpan=3;tr.append(td);root.append(tr);}
  for(const e of filtered){
    const row=el('tr'),time=el('td','time',e.time),status=el('td'),details=el('td','event',e.message);
    const kind=Object.prototype.hasOwnProperty.call(labels,e.kind)?e.kind:'other';
    status.append(el('span','tag tag-'+kind,labels[kind]));
    row.append(time,status,details);root.append(row);
  }
  $('event-count').textContent=filtered.length+' shown · Latest '+events.length+' recorded events (up to 100)';
}
async function update(){
  if(busy)return;busy=true;
  try{
    const response=await fetch('/api/lab/status',{cache:'no-store'});
    if(!response.ok)throw new Error('Status unavailable');
    const data=await response.json();
    for(const key of ['failed','blocked','lock','success','rate_limited']){$(key).textContent=data.counts[key];}
    $('nginx-note').textContent=data.nginx_log_found?'HTTP 429 · Rate limiting':'Nginx log not found';
    if(!data.nginx_log_found) $('rate_limited').textContent='—';
    $('policy').textContent='Lock after '+data.max_attempts+' attempts';
    renderAccounts(data.accounts,data.max_attempts);
    events=data.events;renderEvents();
    $('updated').textContent='Last updated '+data.updated_at+' · 1 s refresh';
    $('connection').classList.remove('offline');$('connection-text').textContent='SERVER ONLINE';
  }catch(e){
    $('connection').classList.add('offline');$('connection-text').textContent='OFFLINE / STALE';
    $('updated').textContent='Waiting for server · Last displayed values may be stale';
  }finally{busy=false;}
}
$('filter').addEventListener('change',renderEvents);
$('refresh').addEventListener('click',update);
$('show').addEventListener('click',()=>{
  const p=$('password'),show=p.type==='password';p.type=show?'text':'password';
  $('show').textContent=show?'Hide':'Show';$('show').setAttribute('aria-label',show?'Hide password':'Show password');
});
$('login-form').addEventListener('submit',async e=>{
  e.preventDefault();const btn=$('submit'),feedback=$('feedback');btn.disabled=true;feedback.className='feedback';feedback.textContent='Checking test credentials…';
  try{
    const response=await fetch('/login',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({username:$('username').value,password:$('password').value,otp:$('otp').value})});
    if(response.status===429){
      feedback.className='feedback bad';feedback.textContent='429 · Nginx rate limit reached. Please wait before retrying.';
      $('password').value='';
      return;
    }
    const data=await response.json();
    if(data.status==='mfa_required'){
        feedback.className='feedback warn';
        feedback.textContent='Enter your Authenticator code.';
        $('otp').focus();
    } else if(data.status==='success'){feedback.className='feedback good';feedback.textContent='200 · Login accepted. Failed-attempt counter reset.';}
    else if(data.status==='locked'){feedback.className='feedback bad';feedback.textContent='403 · Account locked. Access denied.';}
    else if(data.status==='fail'){feedback.className='feedback warn';feedback.textContent='401 · Login rejected. Check the account protection panel.';}
    else{feedback.className='feedback bad';feedback.textContent='Unexpected server response: '+response.status;}
    if(data.status!=='mfa_required'){
        $('password').value='';
        $('otp').value='';
    }
  }catch(e){feedback.className='feedback bad';feedback.textContent='Could not reach the local login server.';}
  finally{btn.disabled=false;update();}
});
$('local-address').textContent=location.host+' · '+(location.port==='8080'?'Nginx proxy':'Local lab');
update();setInterval(update,1000);

async function updatePatterns(){
  const root = $('attack-alerts');
  try {
    const response = await fetch('/api/lab/patterns');
    const alerts = await response.json();
    root.replaceChildren();

    if (!alerts.length) {
      root.append(el('p','muted','No suspicious patterns detected.'));
    }

    for (const alert of alerts) {
      const card = el('div','account');
      card.append(el('strong','',alert.type));
      card.append(el('p','muted',JSON.stringify(alert)));
      root.append(card);
    }
  } catch (e) {
    root.textContent = 'Analyzer unavailable';
  }
}
updatePatterns();
setInterval(updatePatterns,2000);
</script>
</body></html>"""


def dashboard_home():
    return render_template_string(PAGE)


# Attach the dashboard to the existing home route without modifying app.py.
if "home" not in app.view_functions:
    raise RuntimeError("The original Flask home() endpoint was not found.")
app.view_functions["home"] = dashboard_home

if __name__ == "__main__":
    print("AuthGuard dashboard: http://127.0.0.1:5000")
    app.run(host="127.0.0.1", port=5000, debug=False)
