"""AI B backends: the built-in ones from backends.json, overridden by the user's file."""

import json
import os
from dataclasses import dataclass, fields
from pathlib import Path

from invokation.errors import EXIT_BACKEND_FAILED, EXIT_USAGE, InvokationError

BUILTIN_FILE = Path(__file__).with_name("backends.json")
# text: raw prompt on stdin, stdout is the reply.
# agy-stream-json: one NDJSON user message on stdin, reply in the last "result" event.
PROTOCOLS = ("text", "agy-stream-json")


@dataclass(frozen=True)
class Backend:
    """How to call one AI CLI. The prompt always goes on stdin, framed by the protocol."""

    name: str
    command: list[str]
    model_args: list[str]
    read_args: list[str] | None
    noread_args: list[str]
    default_model: str | None
    protocol: str = "text"

    def argv(self, model: str | None, read: bool) -> list[str]:
        model = model or self.default_model
        argv = list(self.command)
        if model:
            argv += [arg.replace("{model}", model) for arg in self.model_args]
        if not read:
            return argv + self.noread_args
        if self.read_args is None:
            raise InvokationError(
                EXIT_USAGE, f"le backend « {self.name} » ne prévoit pas d'accès en lecture (--read)"
            )
        return argv + self.read_args

    def encode(self, prompt: str) -> str:
        """What to write on B's stdin."""
        if self.protocol == "text":
            return prompt
        message = {"event": "user", "message": {"role": "user", "content": prompt}}
        return json.dumps(message, ensure_ascii=False) + "\n"

    def decode(self, out: str) -> str:
        """B's reply from its stdout. Raises InvokationError (code 3) rather than guess."""
        if self.protocol == "text":
            return out
        result = None
        for line in out.splitlines():
            try:
                event = json.loads(line)
            except ValueError:
                continue
            if isinstance(event, dict) and event.get("event") == "result":
                result = event.get("result")
        if not isinstance(result, dict):
            raise InvokationError(
                EXIT_BACKEND_FAILED, f"{self.name} n'a renvoyé aucun événement « result »"
            )
        if result.get("status") != "SUCCESS":
            detail = result.get("error") or result.get("status")
            raise InvokationError(EXIT_BACKEND_FAILED, f"{self.name} a échoué : {detail}")
        response = result.get("response")
        if not isinstance(response, str) or not response.strip():
            raise InvokationError(EXIT_BACKEND_FAILED, f"{self.name} a renvoyé une réponse vide")
        return response


def user_file() -> Path:
    config = os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config"
    return Path(config) / "invokation" / "backends.json"


def _strings(value, nullable=False) -> bool:
    if value is None:
        return nullable
    return isinstance(value, list) and all(isinstance(item, str) for item in value)


def _backend(name: str, entry, source: Path) -> Backend:
    known = {field.name for field in fields(Backend)} - {"name"}
    problem = None
    if not isinstance(entry, dict):
        problem = "doit être un objet"
    elif unknown := sorted(set(entry) - known):
        problem = f"champs inconnus : {', '.join(unknown)}"
    elif not _strings(entry.get("command")) or not entry["command"]:
        problem = "« command » doit être une liste de chaînes non vide"
    elif not all(_strings(entry.get(key, [])) for key in ("model_args", "noread_args")):
        problem = "« model_args » et « noread_args » doivent être des listes de chaînes"
    elif not _strings(entry.get("read_args"), nullable=True):
        problem = "« read_args » doit être une liste de chaînes ou null"
    elif not isinstance(entry.get("default_model"), str | None):
        problem = "« default_model » doit être une chaîne"
    elif entry.get("protocol", "text") not in PROTOCOLS:
        problem = f"« protocol » doit valoir {' ou '.join(PROTOCOLS)}"
    if problem:
        raise InvokationError(EXIT_USAGE, f"backend « {name} » invalide dans {source} : {problem}")
    return Backend(
        name=name,
        command=entry["command"],
        model_args=entry.get("model_args", []),
        read_args=entry.get("read_args"),
        noread_args=entry.get("noread_args", []),
        default_model=entry.get("default_model"),
        protocol=entry.get("protocol", "text"),
    )


def _read(source: Path) -> dict:
    try:
        data = json.loads(source.read_text(encoding="utf-8"))
    except (OSError, ValueError) as err:
        raise InvokationError(EXIT_USAGE, f"impossible de lire {source} : {err}") from err
    if not isinstance(data, dict):
        raise InvokationError(EXIT_USAGE, f"{source} doit contenir un objet JSON")
    return {name: _backend(name, entry, source) for name, entry in data.items()}


def load() -> dict[str, Backend]:
    """Built-in backends, then the user's entries, which add to or replace them."""
    loaded = _read(BUILTIN_FILE)
    if user_file().exists():
        loaded |= _read(user_file())
    return loaded
