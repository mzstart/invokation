"""Shared test helpers: isolated environment and in-process CLI runs."""

import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIXTURES = ROOT / "tests" / "fixtures"
FAKES = ROOT / "tests" / "fakes"
sys.path.insert(0, str(ROOT / "skill"))

from invokation.cli import main  # noqa: E402


class CliTestCase(unittest.TestCase):
    """Each test gets its own config, data and Claude config dirs, and fakes on PATH."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="invokation-test-"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.claude_dir = self.tmp / "claude"
        self.log = self.tmp / "fake.log"
        env = {
            "CLAUDE_CONFIG_DIR": str(self.claude_dir),
            "CLAUDE_CODE_SESSION_ID": "sess-1",
            "XDG_CONFIG_HOME": str(self.tmp / "config"),
            "XDG_DATA_HOME": str(self.tmp / "data"),
            "FAKE_LOG": str(self.log),
            "INVOKATION_BACKEND": "gemini",  # most tests use the plain-text fake
            "PATH": f"{FAKES}{os.pathsep}{os.environ.get('PATH', '')}",
        }
        patcher = unittest.mock.patch.dict(os.environ, env)
        patcher.start()
        self.addCleanup(patcher.stop)
        for key in ("FAKE_REPLY", "FAKE_EXIT", "FAKE_SLEEP", "FAKE_EMPTY", "FAKE_STDERR"):
            os.environ.pop(key, None)

    def install_transcript(self, fixture="basic.jsonl", session="sess-1"):
        target = self.claude_dir / "projects" / "-home-x" / f"{session}.jsonl"
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(FIXTURES / fixture, target)
        return target

    def run_cli(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main(list(argv))
        return code, out.getvalue(), err.getvalue()

    def write_user_backends(self, backends: dict):
        path = self.tmp / "config" / "invokation" / "backends.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(backends), encoding="utf-8")

    def calls(self) -> list[dict]:
        """Every call the fake AI CLIs received, oldest first."""
        if not self.log.exists():
            return []
        return [json.loads(line) for line in self.log.read_text(encoding="utf-8").splitlines()]
