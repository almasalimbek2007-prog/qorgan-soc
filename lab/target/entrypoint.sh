#!/bin/sh
# Start the QORGAN collector (ships sshd log) and then sshd in the foreground.
touch /var/log/sshd.log
python3 /opt/qorgan_collector.py --mode linux --file /var/log/sshd.log --host lab-target --interval 2 &
exec /usr/sbin/sshd -D -E /var/log/sshd.log
