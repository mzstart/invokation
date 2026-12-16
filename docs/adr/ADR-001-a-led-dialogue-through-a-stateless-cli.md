# ADR-001: A runs the A–B dialogue through a stateless CLI

- **Status**: accepted
- **Date**: 2026-12-16
- **Change**: `invokation` (`.skiller/archive/2026-12-16-invokation/`)

## Context

`/invokation` lets the chat AI (A: Claude Code, agy or another host) bring in a second AI (B) to join, debate, settle or check. A and B must be able to talk turn by turn in the chat while the user watches. The skill also has to work in hosts with very different tools. B must never be able to write, and secrets must not leak to it.

## Decision

- **The CLI makes one call per turn and keeps no process between calls.** `invokation ask` sends one prompt to B through B's own CLI and prints B's reply. The state of a dialogue lives in an exchange file (`$XDG_DATA_HOME/invokation/*.md`). `--continue FILE` replays it to B on the next call.
- **A leads the dialogue, as `SKILL.md` instructs.** A writes each message in the chat, calls the CLI, quotes B's reply verbatim and answers it. It stops when B writes `[FIN]`, when A agrees, at the turn cap (`--max-turns`, 5 by default) or when a call fails. A then writes the synthesis. The CLI, not A, tells B the turn number and when to conclude.
- **B is read-only.** By default B runs in an empty temporary folder, with its tools turned off when its CLI allows it (`claude --tools ""`) and in plan or sandbox mode otherwise (`agy --mode plan --sandbox`). `--read` gives it read access to the working folder, never write access. Every text sent to B is masked first.
- **Hosts other than Claude Code send their own account.** A writes `--context FILE`, because only Claude Code's transcript can be found on disk.

## Consequences

- Any host that can run a shell command can be A, and any CLI that reads stdin can be B. A user adds a backend in `backends.json`.
- An automated loop between the two AIs would be cheaper, but A could not then react in the chat between turns, and the user would not see each turn as it happens.
- In Claude Code, B sees A's earlier dialogue turns twice: once in the session transcript and once in the exchange file. This is accepted as harmless.
- The turn cap is not stored in the exchange file, so A must pass the same `--max-turns` on every call.
