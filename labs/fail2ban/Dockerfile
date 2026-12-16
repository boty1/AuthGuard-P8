FROM debian:bookworm-slim
RUN apt-get update && apt-get install -y \
    python3 python3-flask nginx fail2ban iptables curl \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /lab
COPY . /lab/
COPY nginx.conf /etc/nginx/nginx.conf
COPY authguard.local /etc/fail2ban/jail.d/authguard.local
RUN mkdir -p /run/fail2ban /var/log/nginx
CMD ["/bin/sh", "/lab/start.sh"]
