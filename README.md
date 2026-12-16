# invokation

Skill (`/invokation`): during a chat with AI A (Claude Code, agy or another AI), call a second AI,
AI B, to join the discussion, debate a point, settle a question, or check an answer. B may be
the same model as A. A and B then talk turn by turn in the chat, until they agree or reach a cap
(5 replies from B by default); the user watches, then A writes a synthesis.

B receives the conversation and A's message, through B's own CLI (`agy`, `gemini`, `claude`, or
any CLI you declare), with secrets masked. In Claude Code the conversation is the session
transcript (messages and shortened tool calls); elsewhere A writes an account of it and passes
`--context`. The exchange is saved as Markdown.

**[Interactive demo →](https://mzstart.github.io/invokation/)**: six scenarios replayed in a
simulated chat, with the command A runs and what B actually receives.

## How it works

```
You ──/invokation agy──▶ AI A (the chat) ──invokation ask──▶ AI B (agy, claude, gemini…)
                              ▲                                   │
                              └──── B's reply, quoted in the chat ┘   (repeat until agreement)
```

1. A writes a message for B and runs `invokation ask`. The CLI reads the conversation (the
   Claude Code transcript, or A's account with `--context`), masks secrets, builds the prompt
   for the chosen mode, and calls B's CLI read-only.
2. A quotes B's reply in the chat (`**B (agy · turn 1/5):**`) and answers it with
   `--continue`. Each call is stateless; the exchange file holds the history.
3. The dialogue stops when B writes `[FIN]`, when A agrees, when the turn cap is reached (B must
   conclude on its last turn), or when B fails. A then writes a synthesis.

The design is recorded in [ADR-001](docs/adr/ADR-001-a-led-dialogue-through-a-stateless-cli.md).

## Usage scenarios

| You type | What happens |
| :--- | :--- |
| `/invokation agy` | agy reads the chat and gives its own view (mode `participate`); it adds a nuance, agrees, ends with `[FIN]` |
| `/invokation claude debate in 3 turns: tabs vs spaces` | From agy: agy writes an account (`--context`), debates Claude for 3 turns, then sums up agreements and disagreements |
| `/invokation agy arbitrate` | agy weighs SQLite vs PostgreSQL and ends with `Verdict : SQLite…`; A adopts it or answers back |
| `/invokation claude verify` | Another Claude instance checks A's last answer: `Verdict : incorrect`, with the correction |
| A `.env` was pasted in the chat | `DB_PASSWORD=…` and `sk-…` keys reach B as `[REDACTED]`; the header shows `2 secret(s) masqué(s)` |
| `/invokation claude verify, it can read the folder` | `--read`: B reads the code with `Read,Grep,Glob` only and finds a missed edge case |

## Install

```bash
git clone https://github.com/mzstart/invokation.git && cd invokation
ln -s "$PWD/skill" ~/.claude/skills/invokation          # Claude Code (or $CLAUDE_CONFIG_DIR/skills)
ln -s "$PWD/skill" ~/.gemini/config/skills/invokation   # Antigravity (agy)
```

Python 3.12+, standard library only. B's CLI must be installed and logged in.

## Use

In the chat: `/invokation agy` (B reads the conversation and takes part), `/invokation claude
verify`, `/invokation have Gemini check your answer`, "debate this with Claude Haiku", "let Gemini
settle it". Requests in French work as well. A backend alone means mode `participate`. From agy, `/invokation
claude` works the same way: agy writes the account and passes it with `--context`. A follows
`skill/SKILL.md`.

The CLI directly:

```bash
python3 skill/invokation backends
python3 skill/invokation transcript                       # what B would receive
python3 skill/invokation ask --mode verify --backend claude --model haiku
python3 skill/invokation ask --mode verify --backend agy --model gemini-4-neon-low
python3 skill/invokation ask --mode debate --max-turns 3 -m "Thesis…"
python3 skill/invokation ask --mode debate --max-turns 3 --continue EXCHANGE.md -m "Rebuttal…"
python3 skill/invokation ask --mode participate --backend claude --context account.md -m "…"
```

| Option | Effect |
| :--- | :--- |
| `--mode` | `participate`, `debate`, `arbitrate`, `verify` |
| `--continue FILE`, `--max-turns N` | Answer B in the same exchange (message required); B replies at most N times (default 5), concludes on the last turn, and may end earlier with a `[FIN]` line, which is stripped and reported |
| `--backend`, `--model` | B's CLI (default `agy`, or `$INVOKATION_BACKEND` when set) and model |
| `--read` | B may read the current folder (read-only); otherwise it runs in an empty folder |
| `--budget`, `--summary` | Transcript cap (150 000 chars); past it, A's summary plus the end |
| `--context FILE` | A's account of the conversation, instead of the transcript (hosts other than Claude Code) |
| `--timeout` | Seconds before B is killed (default 300) |

Exit codes: 0 ok, 1 usage, 2 B's CLI missing, 3 B failed, 4 timeout, 5 no transcript,
6 transcript or account over budget.

## Backends

| Backend | CLI | B's rights |
| :--- | :--- | :--- |
| `gemini` | Gemini CLI. Google no longer accepts its personal sign-in: it needs `GEMINI_API_KEY` | `--approval-mode plan` with `--read` |
| `claude` | Claude Code | tools off; `Read,Grep,Glob` with `--read` |
| `agy` | Antigravity CLI (`agy models` lists the models) | always `--mode plan --sandbox` |

Built-in backends are in `skill/invokation/backends.json`. Add or replace one in
`$XDG_CONFIG_HOME/invokation/backends.json` (`~/.config/…`):

```json
{"mistral": {"command": ["mistral-cli", "--print"], "model_args": ["--model", "{model}"],
             "read_args": null, "noread_args": [], "default_model": "mistral-large"}}
```

The prompt always goes on stdin. `read_args: null` means the backend cannot read files safely,
so `--read` is refused for it. `protocol` is `text` by default (raw prompt in, stdout out);
`agy-stream-json` sends one NDJSON user message and reads the reply from agy's final `result`
event, since `agy -p` ignores a plain stdin.

## Data

- Exchanges: `$XDG_DATA_HOME/invokation/` (`~/.local/share/invokation/`).
- Transcript: `$CLAUDE_CONFIG_DIR/projects/*/<CLAUDE_CODE_SESSION_ID>.jsonl`.
- `agy` keeps its own copy of each conversation under `~/.gemini/antigravity-cli/`.

## Tests

```bash
python3 -m unittest discover -s tests -v
ruff check . && ruff format --check .
```

Tests use fake `agy` / `gemini` / `claude` binaries (`tests/fakes/`); no real AI is called.

## Demo site

`docs/index.html` is a single static page (no dependencies), served by GitHub Pages from `/docs`.
Its dialogues are illustrative; headers, turns, `[FIN]` and masking follow the real CLI. The CLI's
messages and the instructions it sends to B are in French; the site shows them in English.

## License

[MIT](LICENSE)
