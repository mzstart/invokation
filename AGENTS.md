# invokation

Skill (`/invokation`) that, during a chat session with AI A (Claude Code, agy or another AI), calls a second AI (AI B) to join the discussion, debate, settle a question, or check an answer. The skill lives in `skill/` and is installed by symlinking `skill/` into the Claude Code skills folder (`~/.claude/skills/invokation`) and the agy skills folder (`~/.gemini/config/skills/invokation`).

## Skiller Workflow

This repository uses **Skiller** (`.skiller/`) for spec-driven development:
- **Config & Commands**: `.skiller/config.yaml`
- **Living Specs**: `.skiller/specs/` (source of truth for implemented behavior)
- **Active Changes**: `.skiller/changes/<slug>/` (`state.yaml`, `proposal.md`, delta `specs/`, `design.md`, `tasks.md`, `evidence.md`)
- **Domain Glossary**: `GLOSSARY.md` (maps business domain terms to code identifiers)
- **Architecture Decisions**: `docs/adr/`

## Engineering Rules
- Follow `GLOSSARY.md` for naming new symbols, types, and modules.
- Never commit directly to `main` for `feature`, `bugfix`, `migration`, `refactor`, or `discovery` work; use a dedicated branch.
- Every change must record real verification outputs in `evidence.md` (*Prove It Works*).
