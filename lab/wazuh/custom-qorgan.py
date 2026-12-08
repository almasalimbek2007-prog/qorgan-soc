#!/usr/bin/env python3
"""Wazuh custom integration: POST each alert to QORǴAN.

Wazuh calls:  custom-qorgan <alert_file> <api_key> <hook_url>
(configured in ossec.conf <integration>; see lab/wazuh/ossec-integration.xml)
"""
import json
import sys
import urllib.request


def main(argv: list[str]) -> int:
    if len(argv) < 4:
        return 1
    alert_file, api_key, hook_url = argv[1], argv[2], argv[3]
    with open(alert_file) as f:
        alert = json.load(f)
    req = urllib.request.Request(hook_url, data=json.dumps(alert).encode(), method="POST",
                                 headers={"Content-Type": "application/json", "X-API-Key": api_key})
    with urllib.request.urlopen(req, timeout=10) as r:
        r.read()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
