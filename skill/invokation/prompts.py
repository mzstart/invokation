"""The prompt sent to AI B: mode instruction, turn, conversation, then A's message."""

from pathlib import Path

MODES = ("participate", "debate", "arbitrate", "verify")
PROMPTS_DIR = Path(__file__).with_name("prompts")
END_MARKER = "[FIN]"  # B ends its reply with this line to close the dialogue


def instruction(name: str) -> str:
    return (PROMPTS_DIR / f"{name}.md").read_text(encoding="utf-8").strip()


def build(
    mode: str,
    context: str,
    message: str | None,
    history: str | None = None,
    turn: int = 1,
    max_turns: int = 1,
) -> str:
    """Mode instruction, the turn line with the dialogue or conclusion instruction, conversation,
    previous turns, then A's message."""
    closing = instruction("final" if turn >= max_turns else "dialogue")
    parts = [
        instruction(mode),
        f"Tour {turn} sur {max_turns} au plus.\n\n{closing}",
        "## Conversation entre l'utilisateur et l'IA A\n\n" + context.strip(),
    ]
    if history:
        parts.append(history)
    if message:
        parts.append("## Message de A pour toi\n\n" + message.strip())
    return "\n\n".join(parts) + "\n"


def end_marker(reply: str) -> tuple[str, bool]:
    """The reply without a last non-empty line equal to [FIN] (even in backticks or bold), and
    whether it had one."""
    lines = reply.rstrip().splitlines()
    if lines and lines[-1].strip().strip("`*_ ") == END_MARKER:
        return "\n".join(lines[:-1]).rstrip() + "\n", True
    return reply, False
