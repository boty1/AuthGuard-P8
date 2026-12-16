#!/bin/bash
set -eu
ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"
BASE="06934cf7fc3cf95925f276c0fce1342719863a43"
if [ -e runtime ]; then
    echo "runtime/ already exists. Use the existing installation or choose a fresh clone." >&2
    exit 1
fi
mkdir -p runtime
git clone "https://github.com/cybersighzero/bruteforce-defense-lab.git" runtime/web
git -C runtime/web checkout --detach "$BASE"
git -C runtime/web apply --unidiff-zero "$ROOT/patches/web-app.patch"
cp extensions/* runtime/web/
cp requirements.txt runtime/web/
cp -R labs/fail2ban runtime/fail2ban-lab
git -C runtime/web show "$BASE:app.py" > runtime/fail2ban-lab/app.py
git -C runtime/web show "$BASE:users.py" > runtime/fail2ban-lab/users.py
if [ -s patches/fail2ban-app.patch ]; then
    (cd runtime/fail2ban-lab && patch -p1 < "$ROOT/patches/fail2ban-app.patch")
fi
cp -R labs/ssh runtime/ssh-lab
echo "Runtime lab directories created. Follow README.md."
