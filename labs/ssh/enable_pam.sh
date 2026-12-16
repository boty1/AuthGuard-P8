#!/bin/bash
set -eu
cd "$(dirname "$0")"
docker compose exec -T sshbox sh -c '
if ! grep -q "auth required pam_google_authenticator.so" /etc/pam.d/sshd; then
  sed -i "/^@include common-auth/a auth required pam_google_authenticator.so" /etc/pam.d/sshd
fi
sed -i "s/^PasswordAuthentication yes/PasswordAuthentication no/; s/^KbdInteractiveAuthentication no/KbdInteractiveAuthentication yes/" /etc/ssh/sshd_config
grep -qx "AuthenticationMethods keyboard-interactive:pam" /etc/ssh/sshd_config ||
echo "AuthenticationMethods keyboard-interactive:pam" >> /etc/ssh/sshd_config
/usr/sbin/sshd -t && kill -HUP 1
'
