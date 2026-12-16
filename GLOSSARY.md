# Domain Glossary

Map business domain concepts (in the user/spec language) to exact English code identifiers so specs and implementation stay aligned.

| Domain Term (FR / Business) | Code Identifier (EN) | Scope / Module | Notes |
| :--- | :--- | :--- | :--- |
| IA A (l'appelant : Claude Code, agy…) | `A` (turn speaker) | `exchange.py`, `prompts/` | Writes each message, quotes B, runs the dialogue, synthesizes |
| IA B (l'IA invoquée) | `B` (turn speaker), `Backend` | `backends.py` | Reached through its own CLI |
| Backend (CLI d'une IA) | `Backend`, `backends.json` | `backends.py` | `command`, `model_args`, `read_args`, `noread_args`, `default_model`, `protocol`; default `DEFAULT_BACKEND` (`agy`) or `INVOKATION_BACKEND` |
| Protocole d'échange avec le CLI | `protocol`: `text`, `agy-stream-json`; `Backend.encode`, `Backend.decode` | `backends.py` | Antigravity (`agy`) reads NDJSON on stdin |
| Mode (prendre part, débattre, trancher, vérifier) | `MODES`: `participate`, `debate`, `arbitrate`, `verify` | `prompts.py`, `prompts/*.md` | `dialogue.md` (before the cap) or `final.md` (last turn) is added in every mode |
| Transcription de la session | `transcript`, `Section`, `render` | `transcript.py` | Session `.jsonl` rendered as Markdown |
| Compte rendu de A (contexte hors Claude Code) | `account`, `--context` | `transcript.py`, `cli.py` | Replaces the transcript; masked; exit 6 over budget |
| IA hôte (où tourne le skill) | `CLAUDE_CODE_SESSION_ID` | `SKILL.md`, `transcript.locate` | Claude Code: transcript; other hosts: `--context` |
| Budget, résumé de A | `fit`, `--budget`, `--summary` | `transcript.py` | Exit 6 when over budget without a summary |
| Masquage des secrets | `redact` | `redact.py` | Applied to the whole prompt |
| Échange (fichier sauvegardé) | `Exchange`, `Turn` | `exchange.py` | One Markdown file per exchange |
| Tour de dialogue, plafond | `Turn`, `MAX_TURNS`, `--max-turns`, `--continue` | `exchange.py`, `cli.py`, `prompts.build` | B replies at most 5 times by default; « Tour n sur N au plus » |
| Fin du dialogue signalée par B | `END_MARKER` (`[FIN]`), `end_marker` | `prompts.py`, `cli.py` | Last line stripped; `[invokation] B a mis fin au dialogue` |
| Accès en lecture | `--read`, `read_args` | `cli.py`, `backends.py` | Otherwise B runs in an empty folder |
