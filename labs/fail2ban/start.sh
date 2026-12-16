#!/bin/sh
set -eu
python3 dashboard_v2.py &
nginx -t
nginx
exec fail2ban-server -xf start
