# Deliberately weak SSH server for the ISOLATED lab network only. Never expose it.
# Build context is the repository root (see docker-compose.yml) so the collector can be copied.
FROM alpine:3.20
RUN apk add --no-cache openssh-server python3 && ssh-keygen -A
# Lab accounts with weak demo passwords (the point of the exercise is to detect guessing them).
RUN adduser -D -s /bin/sh labuser && echo 'labuser:Summer2026' | chpasswd \
 && adduser -D -s /bin/sh deploy && echo 'deploy:deploy123' | chpasswd
RUN sed -i 's/^#\?PasswordAuthentication.*/PasswordAuthentication yes/; s/^#\?PermitRootLogin.*/PermitRootLogin no/; s/^#\?MaxAuthTries.*/MaxAuthTries 10/' /etc/ssh/sshd_config
COPY collector/qorgan_collector.py /opt/qorgan_collector.py
COPY lab/target/entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh
EXPOSE 22
ENTRYPOINT ["/entrypoint.sh"]
