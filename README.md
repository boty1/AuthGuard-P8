# AuthGuard — Login Security & Brute Force Defense Lab

**Course:** Cyber Attacks and Defences · **Project:** P8 — Login-Hardening

**Student:** Muratbekov Mukhammadbatyi

AuthGuard extends an existing educational Flask login lab with layered authentication defenses,
real-time monitoring, and separate isolated Docker experiments for network-level IP blocking
and SSH authentication. It is intended for synthetic accounts and explicitly approved local labs,
not production deployment.

## Features

| Component | Implementation |
| --- | --- |
| Account lockout | Four failed login attempts lock the synthetic account |
| Progressive delays | Bounded 1, 2 and 4 second delays |
| Nginx rate limiting | Per-IP request throttling with HTTP 429 responses |
| Fail2ban | Nginx error-log filter and container-local iptables bans |
| Web MFA | PyOTP time-based one-time passwords; rejects reused intervals |
| SSH MFA | OpenSSH with PAM Google Authenticator |
| Log analyzer | Groups recent credential failures by IP, username and time |
| Security dashboard | Live account status, Flask and Nginx events, detection alerts |

## Research objective

Compare the behavior of defensive controls against online password guessing while
considering impact on ordinary users. The analyzer uses threshold-based heuristics for
single-account guessing, password spraying and distributed attempts. These flags are not
proof of malicious behavior.

## Technologies

Python, Flask, Requests, PyOTP, Nginx, Docker Compose, Debian Linux, Fail2ban, iptables,
OpenSSH, PAM and Hydra.

## Architecture

```mermaid
flowchart LR
    Client --> Nginx
    Nginx --> Flask
    Flask --> AccountLockout
    Flask --> ProgressiveDelay
    Flask --> TOTP
    Flask --> EventLogs
    Nginx --> EventLogs
    EventLogs --> Dashboard
    NginxErrorLogs --> Fail2ban
    Fail2ban --> ContainerFirewall
    SSHClient --> OpenSSH
    OpenSSH --> PAM_TOTP
```

The web application, Fail2ban Docker lab and SSH Docker lab are separate test environments.
Docker networks are internal; SSH and Fail2ban ports are not published to the host. The web
demo listens on loopback. Only synthetic credentials are used.

## Repository layout

```
extensions/       Dashboard, MFA, log analyzer and host Nginx config
patches/          Changes to the original Flask app (not the original app source)
labs/fail2ban/     Internal Docker network, Nginx and Fail2ban configuration
labs/ssh/         SSH Docker configuration and PAM enable script
setup_runtime.sh  Fetches the original dependency and prepares the three lab directories
runtime/          Generated local lab directories (not committed)
```

This is a separate repository of the extension work, not a copy of the upstream repository.
The original Flask application is fetched at setup time from its original GitHub repository:
[https://github.com/cybersighzero/bruteforce-defense-lab.git](https://github.com/cybersighzero/bruteforce-defense-lab.git). The base commit is `06934cf7fc3cf95925f276c0fce1342719863a43`.
No upstream license was observed when the repository was inspected; original source files are
therefore not republished here. Review upstream terms before distributing modified source.

## Getting started

Requires Python 3.12 or compatible Python 3, Git, and optional local Nginx / Docker Desktop.

```bash
bash setup_runtime.sh
cd runtime/web
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python3 mfa.py
python3 dashboard_v2.py
```

Open http://127.0.0.1:5000. The original synthetic account is `admin` with the test
password `admin123`. Enroll the generated TOTP key in an authenticator app. Never
share the key or emergency codes. Do not reuse these sample passwords elsewhere.

For local Nginx, keep the Flask service running and from `runtime/web` run:

```bash
nginx -t -p "$PWD/" -c "$PWD/nginx-lab.conf"
nginx -p "$PWD/" -c "$PWD/nginx-lab.conf" -g 'daemon off;'
```

Open http://127.0.0.1:8080. Only use the direct backend port for explicitly separated
comparison tests. The local log analyzer API is at `/api/lab/patterns`.

## Fail2ban Docker lab

From the repository root:

```bash
cd runtime/fail2ban-lab
docker compose up -d --build
docker compose ps
docker compose exec target fail2ban-client status authguard
```

Nginx forwards a bounded number of requests and rejects excessive requests with HTTP 429.
The jail tracks the rate-limit error log and applies a 120-second IP ban after two matching
rate-limit events. Firewall permissions are scoped to the target container. Record actual
jail status and firewall rules after the instructor-approved test; do not expose the lab.

## SSH / PAM lab

From the repository root:

```bash
cd runtime/ssh-lab
docker compose up -d --build
docker compose exec tester ssh labuser@sshbox
```

The baseline uses the synthetic password `LabDemo123`. Hydra is installed in the lab
image for the course's bounded test-load exercise. To enroll a fresh authenticator token
and enable PAM TOTP:

```bash
docker compose exec -u labuser sshbox google-authenticator -t -d -f -r 3 -R 30 -w 3 -e 0 -l AuthGuard-SSH
bash enable_pam.sh
docker compose exec tester ssh labuser@sshbox
```

Use a local authenticator app and do not disclose credentials or TOTP setup material.
The PAM enrollment state lives inside the disposable SSH container and must be re-enrolled
after recreation. Stop the lab using `docker compose down` after testing.

## Observed checks during development

These are observations reported during local testing, not a complete experimental evaluation.

| Control | Observation |
| --- | --- |
| Account lockout | Account locked after four wrong passwords; correct password then rejected |
| Nginx | Two HTTP 401 responses and a subsequent HTTP 429 |
| Progressive delays | Measured response times: 1.007390 s, 2.008330 s, 4.008232 s |
| Fail2ban | Two matching Nginx error-log events; one internal test IP banned |
| Log analyzer | Three unsuccessful requests from one source flagged as single-account guessing |
| SSH | Baseline password authentication and PAM verification-code prompt observed |

Still to verify: successful SSH MFA sign-in, web MFA sign-in, full Hydra comparison, real
multi-account and multi-source detection exercises, false-positive measurements and the
complete comparison with the assigned research. The instructor's original task also
suggests DVWA or WordPress; the Flask substitution requires approval.

## Attribution and security

Original Flask lab: Pratima Narang / [cybersighzero](https://github.com/cybersighzero).
This repository contains subsequent extension files and configuration patches. AI assistance
was used during implementation and troubleshooting; the student must understand the code,
perform the experiments and disclose AI use according to the course policy.

The setup is an educational lab. Synthetic credentials are deliberately weak, Flask serves
local HTTP, account counters are in memory, the delays block a request thread, and the
dashboard/API are intended for the isolated test operator. No production deployment is claimed.
Logs, secrets, QR codes, recovery codes, virtual environments and generated runtime files
must not be committed.
