#!/usr/bin/env python3
"""Fake AI CLI used by the tests (installed as gemini, claude and mistral-cli on PATH).

Logs argv, cwd, the cwd listing, stdin and its pid as one JSON line in $FAKE_LOG, then
behaves as told: FAKE_SLEEP seconds, FAKE_EXIT code (with FAKE_STDERR), FAKE_EMPTY for
no output, else prints FAKE_REPLY.
"""

import json
import os
import sys
import time

stdin = sys.stdin.read()
call = {
    "argv": [os.path.basename(sys.argv[0]), *sys.argv[1:]],
    "cwd": os.getcwd(),
    "cwd_listing": sorted(os.listdir(".")),
    "stdin": stdin,
    "pid": os.getpid(),
}
with open(os.environ["FAKE_LOG"], "a", encoding="utf-8") as log:
    log.write(json.dumps(call) + "\n")
    log.flush()

time.sleep(float(os.environ.get("FAKE_SLEEP", "0")))
code = int(os.environ.get("FAKE_EXIT", "0"))
if code:
    sys.stderr.write(os.environ.get("FAKE_STDERR", "boom"))
    sys.exit(code)
if not os.environ.get("FAKE_EMPTY"):
    print(os.environ.get("FAKE_REPLY", "Réponse de B."))
