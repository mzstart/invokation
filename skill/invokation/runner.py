"""Run AI B: prompt on stdin, in a given cwd, killed (with its children) on timeout."""

import os
import shutil
import signal
import subprocess

from invokation.errors import (
    EXIT_BACKEND_FAILED,
    EXIT_BACKEND_MISSING,
    EXIT_TIMEOUT,
    InvokationError,
)

STDERR_LIMIT = 2000


def _tail(text: str) -> str:
    text = text.strip()
    if len(text) <= STDERR_LIMIT:
        return text
    return f"[…tronqué, {len(text)} caractères au total] " + text[-STDERR_LIMIT:]


def run(argv: list[str], stdin: str, cwd: str, timeout: float) -> str:
    """B's reply (stdout). Raises InvokationError with code 2, 3 or 4, never invents output."""
    if shutil.which(argv[0]) is None:
        raise InvokationError(EXIT_BACKEND_MISSING, f"commande absente du PATH : {argv[0]}")
    process = subprocess.Popen(
        argv,
        cwd=cwd,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        start_new_session=True,
    )
    try:
        out, err = process.communicate(stdin, timeout=timeout)
    except subprocess.TimeoutExpired:
        os.killpg(process.pid, signal.SIGKILL)
        process.communicate()
        raise InvokationError(
            EXIT_TIMEOUT, f"{argv[0]} n'a pas répondu en {timeout:g} s : processus tué"
        ) from None
    if process.returncode != 0:
        raise InvokationError(
            EXIT_BACKEND_FAILED,
            f"{argv[0]} a échoué (code {process.returncode}) : {_tail(err) or '(stderr vide)'}",
        )
    if not out.strip():
        raise InvokationError(EXIT_BACKEND_FAILED, f"{argv[0]} a renvoyé une réponse vide")
    return out
