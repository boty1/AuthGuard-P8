FROM debian:bookworm-slim

RUN apt-get update && apt-get install -y \
    openssh-server openssh-client \
    libpam-google-authenticator hydra \
    && rm -rf /var/lib/apt/lists/*

RUN useradd -m -s /bin/bash labuser \
    && echo 'labuser:LabDemo123' | chpasswd \
    && mkdir -p /run/sshd

COPY sshd_config /etc/ssh/sshd_config

CMD ["sh", "-c", "ssh-keygen -A && exec /usr/sbin/sshd -D -e"]
