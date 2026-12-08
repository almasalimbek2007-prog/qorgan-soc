"""Attack SIMULATOR for the isolated QORGAN lab.

Safety guards (cannot be disabled by flags):
  * the target must be the hostname 'lab-target';
  * it must resolve to an address inside LAB_SUBNET (172.31.250.0/24, an internal Docker network
    with no internet access);
  * attempts are rate-limited and capped.

Scenarios:
  bruteforce   many passwords against one account (-> BRUTE_FORCE, high)
  spray        one password against many accounts (-> PASSWORD_SPRAY, high)
  compromise   brute-force that finally succeeds  (-> BRUTE_FORCE_SUCCESS, critical)
"""
import argparse
import ipaddress
import socket
import sys
import time

import paramiko

LAB_SUBNET = ipaddress.ip_network("172.31.250.0/24")
ALLOWED_TARGETS = {"lab-target"}
MAX_ATTEMPTS = 60

PASSWORDS = ["123456", "password", "qwerty", "admin", "letmein", "welcome", "Password1", "root", "toor",
             "111111", "abc123", "iloveyou", "monkey", "dragon", "master"]
USERS = ["root", "admin", "test", "oracle", "ubuntu", "guest", "postgres", "labuser"]


def resolve_lab_target(host: str) -> str:
    if host not in ALLOWED_TARGETS:
        sys.exit(f"refusing: '{host}' is not an approved lab target {sorted(ALLOWED_TARGETS)}")
    try:
        ip = ipaddress.ip_address(socket.gethostbyname(host))
    except socket.gaierror:
        sys.exit(f"refusing: cannot resolve '{host}' - run inside the lab network (docker compose --profile lab)")
    if ip not in LAB_SUBNET:
        sys.exit(f"refusing: {host} resolves to {ip}, outside the isolated lab subnet {LAB_SUBNET}")
    return str(ip)


def try_login(ip: str, user: str, password: str) -> bool:
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    try:
        c.connect(ip, username=user, password=password, timeout=5, allow_agent=False, look_for_keys=False,
                  banner_timeout=5, auth_timeout=5)
        return True
    except paramiko.AuthenticationException:
        return False
    except (paramiko.SSHException, OSError) as e:
        print(f"  connection issue: {e}")
        return False
    finally:
        c.close()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("scenario", choices=["bruteforce", "spray", "compromise"])
    ap.add_argument("--target", default="lab-target")
    ap.add_argument("--delay", type=float, default=0.3, help="seconds between attempts (min 0.1)")
    args = ap.parse_args()
    ip = resolve_lab_target(args.target)
    delay = max(0.1, args.delay)

    if args.scenario == "bruteforce":
        attempts = [("labuser", p) for p in PASSWORDS]
    elif args.scenario == "spray":
        attempts = [(u, "Winter2026!") for u in USERS]
    else:
        attempts = [("deploy", p) for p in PASSWORDS[:10]] + [("deploy", "deploy123")]

    print(f"[lab] scenario={args.scenario} target={args.target} ({ip}) attempts={len(attempts)}")
    for user, pw in attempts[:MAX_ATTEMPTS]:
        ok = try_login(ip, user, pw)
        print(f"  {user}:{'*' * len(pw)} -> {'SUCCESS' if ok else 'fail'}")
        time.sleep(delay)
    print("[lab] done - check QORGAN dashboard / alerts")
    return 0


if __name__ == "__main__":
    sys.exit(main())
