"""Find the current Claude Code session transcript and render it as markdown for AI B."""

import json
import os
import re
from dataclasses import dataclass
from pathlib import Path

from invokation.errors import EXIT_NO_TRANSCRIPT, EXIT_TOO_LONG, InvokationError

TOOL_LIMIT = 2000
_REMINDER_RE = re.compile(r"<system-reminder>.*?</system-reminder>", re.DOTALL)
_ROLE_TITLES = {"user": "### Utilisateur", "assistant": "### A (Claude)"}


@dataclass(frozen=True)
class Section:
    """Consecutive transcript entries of one role, rendered with their heading."""

    role: str
    text: str


def locate(override: str | None) -> Path:
    """`--transcript` path, else `$CLAUDE_CONFIG_DIR/projects/*/<CLAUDE_CODE_SESSION_ID>.jsonl`."""
    if override:
        path = Path(override).expanduser()
        if not path.is_file():
            raise InvokationError(EXIT_NO_TRANSCRIPT, f"Transcription introuvable : {path}")
        return path
    session = os.environ.get("CLAUDE_CODE_SESSION_ID")
    if not session:
        raise InvokationError(
            EXIT_NO_TRANSCRIPT,
            "CLAUDE_CODE_SESSION_ID absent : hors de Claude Code, rédige un compte rendu de la "
            "conversation et passe --context FICHIER (ou --transcript PATH).",
        )
    config_dir = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")
    pattern = f"projects/*/{session}.jsonl"
    matches = sorted(config_dir.glob(pattern))
    if not matches:
        raise InvokationError(
            EXIT_NO_TRANSCRIPT, f"Transcription introuvable : {config_dir / pattern}"
        )
    return matches[0]


def _truncate(text: str) -> str:
    if len(text) <= TOOL_LIMIT:
        return text
    return f"{text[:TOOL_LIMIT]} […tronqué, {len(text)} caractères au total]"


def _result_text(content) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(b.get("text", "") for b in content if isinstance(b, dict))
    return ""


def _blocks(entry: dict, tool_names: dict[str, str]) -> list[str]:
    """Rendered pieces of one transcript entry (empty when nothing is kept)."""
    content = entry.get("message", {}).get("content")
    if isinstance(content, str):
        content = [{"type": "text", "text": content}]
    if not isinstance(content, list):
        return []
    pieces = []
    for block in content:
        if not isinstance(block, dict):
            continue
        kind = block.get("type")
        if kind == "text":
            text = _REMINDER_RE.sub("", block.get("text", "")).strip()
            if text:
                pieces.append(text)
        elif kind == "tool_use":
            name = block.get("name", "?")
            tool_names[block.get("id", "")] = name
            call = json.dumps(block.get("input", {}), ensure_ascii=False)
            pieces.append(f"[outil {name}] {_truncate(call)}")
        elif kind == "tool_result":
            name = tool_names.get(block.get("tool_use_id", ""), "?")
            result = _REMINDER_RE.sub("", _result_text(block.get("content"))).strip()
            pieces.append(f"[résultat {name}] {_truncate(result)}")
    return pieces


def sections(path: Path) -> list[Section]:
    """The session as role sections: user and A text in full, tools truncated, no thinking."""
    out: list[Section] = []
    tool_names: dict[str, str] = {}
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            try:
                entry = json.loads(line)
            except json.JSONDecodeError:
                continue
            if not isinstance(entry, dict) or entry.get("type") not in _ROLE_TITLES:
                continue
            role = entry["type"]
            if entry.get("isSidechain") or entry.get("isMeta"):
                continue
            pieces = _blocks(entry, tool_names)
            if not pieces:
                continue
            if out and out[-1].role == role:
                out[-1] = Section(role, "\n\n".join([out[-1].text, *pieces]))
            else:
                out.append(Section(role, "\n\n".join([_ROLE_TITLES[role], *pieces])))
    return out


def join(parts: list[Section]) -> str:
    return "\n\n".join(part.text for part in parts) + "\n"


def render(path: Path) -> str:
    """Markdown view of the whole session."""
    return join(sections(path))


def account(text: str, budget: int) -> str:
    """A's own account of the conversation (`--context`), used when there is no transcript."""
    if len(text) > budget:
        raise InvokationError(
            EXIT_TOO_LONG,
            f"compte rendu de {len(text)} caractères pour un budget de {budget} : "
            "raccourcis le compte rendu ou augmente --budget.",
        )
    return f"### Compte rendu de la conversation, rédigé par A\n\n{text.strip()}\n"


def fit(parts: list[Section], budget: int, summary: str | None) -> str:
    """The whole transcript if it fits in `budget` characters; otherwise A's summary, the first
    user message and the longest tail that still fits. Without a summary, exit code 6."""
    full = join(parts)
    if len(full) <= budget:
        return full
    if summary is None:
        raise InvokationError(
            EXIT_TOO_LONG,
            f"transcription de {len(full)} caractères pour un budget de {budget} : "
            f"les {len(full) - budget} premiers seraient omis. Rédige un résumé de la "
            "conversation et relance avec --summary FICHIER.",
        )
    first = next((i for i, part in enumerate(parts) if part.role == "user"), 0)
    rest = join(parts[first + 1 :])
    head = (
        "## Résumé de la conversation, rédigé par A\n\n"
        f"{summary.strip()}\n\n"
        "## Premier message de l'utilisateur\n\n"
        f"{parts[first].text}\n\n"
    )
    label = "## Fin de la conversation (début omis, voir le résumé)\n\n…"
    room = budget - len(head) - len(label)
    if room <= 0:
        raise InvokationError(
            EXIT_TOO_LONG,
            f"le résumé et le premier message dépassent déjà le budget de {budget} caractères : "
            "raccourcis le résumé ou augmente --budget.",
        )
    return head + label + rest[-room:]
