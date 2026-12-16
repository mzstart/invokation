"""Exchange files: the markdown record of A's messages and B's replies (never the transcript).

They also carry a dialogue from one `ask` to the next (`--continue FILE`).
"""

import os
import re
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from invokation.errors import EXIT_USAGE, InvokationError

_HEADER = (
    "<!-- invokation mode={mode} backend={backend} model={model} "
    "session={session} created={created} -->"
)
_HEADER_RE = re.compile(
    r"<!-- invokation mode=(\S+) backend=(\S+) model=(\S+) session=(\S+) created=(\S+) -->"
)
_TURN_RE = re.compile(r"^<!-- invokation:turn ([AB]) -->\n## [AB] — tour \d+\n", re.MULTILINE)


@dataclass(frozen=True)
class Turn:
    speaker: str  # "A" or "B"
    text: str


@dataclass
class Exchange:
    path: Path
    mode: str
    backend: str
    model: str | None
    session: str
    created: str
    turns: list[Turn] = field(default_factory=list)

    @property
    def b_turns(self) -> list[Turn]:
        return [turn for turn in self.turns if turn.speaker == "B"]

    def add(self, speaker: str, text: str) -> "Exchange":
        self.turns.append(Turn(speaker, text.strip()))
        return self

    def _numbered(self):
        counts = {"A": 0, "B": 0}
        for turn in self.turns:
            counts[turn.speaker] += 1
            yield turn, counts[turn.speaker]

    def history(self) -> str:
        """The previous turns, as sent to B when the exchange continues."""
        parts = ["## Échange précédent entre A et toi (B)"]
        parts += [f"### {t.speaker} — tour {n}\n\n{t.text}" for t, n in self._numbered()]
        return "\n\n".join(parts)

    def save(self) -> "Exchange":
        header = _HEADER.format(
            mode=self.mode,
            backend=self.backend,
            model=self.model or "-",
            session=self.session,
            created=self.created,
        )
        parts = [header, f"# Invokation : {self.mode} avec {self.backend}"]
        parts += [
            f"<!-- invokation:turn {t.speaker} -->\n## {t.speaker} — tour {n}\n\n{t.text}"
            for t, n in self._numbered()
        ]
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text("\n\n".join(parts) + "\n", encoding="utf-8")
        return self


def data_dir() -> Path:
    data = os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share"
    return Path(data) / "invokation"


def create(mode: str, backend: str, model: str | None, session: str) -> Exchange:
    """A new, empty exchange whose file name does not exist yet."""
    now = datetime.now().astimezone()
    stem = f"{now:%Y%m%d-%H%M%S}-{mode}-{backend}"
    path, n = data_dir() / f"{stem}.md", 1
    while path.exists():
        n += 1
        path = data_dir() / f"{stem}-{n}.md"
    return Exchange(path, mode, backend, model, session, now.isoformat(timespec="seconds"))


def load(path: Path) -> Exchange:
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as err:
        raise InvokationError(EXIT_USAGE, f"fichier d'échange illisible : {err}") from err
    header = _HEADER_RE.match(text)
    if not header:
        raise InvokationError(EXIT_USAGE, f"{path} n'est pas un fichier d'échange invokation")
    mode, backend, model, session, created = header.groups()
    exchange = Exchange(path, mode, backend, None if model == "-" else model, session, created)
    chunks = _TURN_RE.split(text)[1:]  # speaker, text, speaker, text, ...
    for speaker, body in zip(chunks[::2], chunks[1::2], strict=True):
        exchange.add(speaker, body)
    return exchange
