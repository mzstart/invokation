# Tasks (Vertical Slices): Skill `/invokation`

> Each slice delivers a complete, testable end-to-end increment and references the `REQ-*` IDs it satisfies.
> Execute slices sequentially unless explicitly approved otherwise.

- [x] **SLICE-01**: Transcription : la trouver, la rendre en texte et masquer les secrets (`invokation transcript`)
  - **Covers**: `REQ-INVOKATION-001` (Session courante, Transcription introuvable), `REQ-INVOKATION-002` (Filtrage), `REQ-INVOKATION-003` (pour la sortie `transcript`)
  - **Depends on**: None
  - **Files**: `skill/invokation/{__main__,cli,errors,transcript,redact}.py`, `tests/test_transcript.py`, `tests/test_redact.py`, `tests/fixtures/*.jsonl`
  - **TDD Mode**: `strict`
  - **Verification**: `python3 -m unittest discover -s tests -v && ruff check . && ruff format --check .`
  - **Commit**: `feat(invokation): locate, render and redact the session transcript`

- [x] **SLICE-02**: `ask` : les modes, les backends configurables, le choix du modèle, `--read` et la gestion des échecs (`invokation backends`)
  - **Covers**: `REQ-INVOKATION-003` (Clé dans un résultat d'outil), `REQ-INVOKATION-005`, `REQ-INVOKATION-006`, `REQ-INVOKATION-007`, `REQ-INVOKATION-008`, `REQ-INVOKATION-009`
  - **Depends on**: `SLICE-01`
  - **Files**: `skill/invokation/{cli,backends,runner,prompts}.py`, `skill/invokation/backends.json`, `skill/invokation/prompts/*.md`, `tests/test_ask.py`, `tests/test_backends.py`, `tests/fakes/*`
  - **TDD Mode**: `strict`
  - **Verification**: `python3 -m unittest discover -s tests -v && ruff check . && ruff format --check .`
  - **Commit**: `feat(invokation): ask an AI B through configurable CLI backends`

- [x] **SLICE-03**: Transcription trop longue : arrêt avec le code 6, ou envoi du résumé de A suivi de la fin
  - **Covers**: `REQ-INVOKATION-004`
  - **Depends on**: `SLICE-02`
  - **Files**: `skill/invokation/{transcript,cli}.py`, `tests/test_transcript.py`, `tests/test_ask.py`
  - **TDD Mode**: `strict`
  - **Verification**: `python3 -m unittest discover -s tests -v && ruff check . && ruff format --check .`
  - **Commit**: `feat(invokation): fit long transcripts within budget with A's summary`

- [x] **SLICE-04**: Sauvegarde des échanges et débat en 2 tours (`--continue`)
  - **Covers**: `REQ-INVOKATION-010`, `REQ-INVOKATION-011`
  - **Depends on**: `SLICE-02`
  - **Files**: `skill/invokation/{exchange,cli,prompts}.py`, `skill/invokation/prompts/debate_final.md`, `tests/test_exchange.py`, `tests/test_ask.py`
  - **TDD Mode**: `strict`
  - **Verification**: `python3 -m unittest discover -s tests -v && ruff check . && ruff format --check .`
  - **Commit**: `feat(invokation): save exchanges and run two-turn debates`

- [x] **SLICE-05**: `SKILL.md`, installation du skill et essais réels avec Gemini et Claude
  - **Covers**: `REQ-INVOKATION-012` (Utilisation réelle)
  - **Blocked**: essai réel Gemini (b). Google n'accepte plus le client OAuth personnel de Gemini CLI ; décision de l'utilisateur requise (voir evidence.md)
  - **Depends on**: `SLICE-03`, `SLICE-04`
  - **Files**: `skill/SKILL.md`, `README.md`, `GLOSSARY.md`, `skill/invokation/backends.json` (ajustements si l'essai réel l'exige), `skill/invokation/runner.py` (environnement de l'appel imbriqué)
  - **TDD Mode**: `escape-hatch (see design.md)` pour `SKILL.md` ; `strict` pour tout ajustement de `runner.py`
  - **Verification**: `python3 -m unittest discover -s tests -v && ruff check . && ruff format --check . && python3 skill/invokation backends && python3 skill/invokation ask --backend gemini --mode verify --transcript tests/fixtures/basic.jsonl && python3 skill/invokation ask --backend claude --model haiku --mode verify --transcript tests/fixtures/basic.jsonl`
  - **Commit**: `feat(invokation): add the /invokation skill instructions and install it`

- [x] **SLICE-06**: backend Antigravity (`agy`) par le protocole `agy-stream-json`
  - **Covers**: `REQ-INVOKATION-006` (Backends configurables), `REQ-INVOKATION-012` (Utilisation réelle)
  - **Why**: Google n'accepte plus le client OAuth personnel de Gemini CLI (SLICE-05 b) ; l'utilisateur a choisi d'ajouter `agy`. `agy -p` ignore stdin en mode texte, mais lit un message NDJSON sur stdin avec `--input-format stream-json`, ce qui garde la règle « prompt toujours sur stdin ».
  - **Depends on**: `SLICE-05`
  - **Files**: `skill/invokation/backends.py`, `skill/invokation/backends.json`, `skill/invokation/cli.py`, `tests/fakes/agy`, `tests/test_backends.py`, `tests/test_ask.py`, `skill/SKILL.md`, `README.md`, `GLOSSARY.md`
  - **TDD Mode**: `strict`
  - **Verification**: `python3 -m unittest discover -s tests -v && ruff check . && ruff format --check . && python3 skill/invokation ask --backend agy --mode verify --transcript tests/fixtures/basic.jsonl`
  - **Commit**: `feat(invokation): add the Antigravity (agy) backend over stream-json`

- [x] **SLICE-07**: contexte rédigé par A (`--context FILE`)
  - **Covers**: `REQ-INVOKATION-013` (tous les scénarios)
  - **Depends on**: `SLICE-06`
  - **Files**: `skill/invokation/cli.py`, `skill/invokation/transcript.py`, `tests/test_ask.py`, `tests/test_transcript.py`
  - **TDD Mode**: `strict`
  - **Verification**: `python3 -m unittest discover -s tests -v && ruff check . && ruff format --check .`
  - **Commit**: `feat(invokation): accept a context written by A with --context`

- [x] **SLICE-08**: `/invokation <backend> [mode]`, IA hôte autre que Claude Code, installation dans agy
  - **Covers**: `REQ-INVOKATION-012` (Backend seul, Utilisation réelle), `REQ-INVOKATION-014`
  - **Depends on**: `SLICE-07`
  - **Files**: `skill/SKILL.md`, `README.md`, `GLOSSARY.md`, lien `~/.gemini/config/skills/invokation`
  - **TDD Mode**: `escape-hatch (see design.md)`
  - **Verification**: `python3 -m unittest discover -s tests -v && ruff check . && ruff format --check .`, plus les preuves (a), (b) et (c) de `design.md`
  - **Commit**: `feat(invokation): run /invokation from agy and default to participate`

- [x] **SLICE-09**: dialogue en plusieurs tours dans tous les modes (`--continue`, `--max-turns`, `[FIN]`)
  - **Covers**: `REQ-INVOKATION-011` (tous les scénarios)
  - **Depends on**: `SLICE-08`
  - **Files**: `skill/invokation/cli.py`, `skill/invokation/prompts.py`, `skill/invokation/prompts/{dialogue,final}.md` (remplace `debate_final.md`), `tests/test_ask.py`
  - **TDD Mode**: `strict`
  - **Verification**: `python3 -m unittest discover -s tests -v && ruff check . && ruff format --check .`
  - **Commit**: `feat(invokation): let A and B keep talking with --continue in every mode`

- [x] **SLICE-10**: A mène le dialogue dans le chat (`SKILL.md`)
  - **Covers**: `REQ-INVOKATION-012` (Dialogue dans le chat), `REQ-INVOKATION-014` (Utilisation réelle depuis agy)
  - **Depends on**: `SLICE-09`
  - **Files**: `skill/SKILL.md`, `README.md`, `GLOSSARY.md`
  - **TDD Mode**: `escape-hatch (see design.md)`
  - **Verification**: `python3 -m unittest discover -s tests -v && ruff check . && ruff format --check .`, plus les preuves (d) et (e) de `design.md`
  - **Commit**: `feat(invokation): run the A-B dialogue in the chat`

- [x] **SLICE-11**: `agy` devient le backend par défaut, modifiable avec `INVOKATION_BACKEND` (demandé au Gate 2)
  - **Covers**: `REQ-INVOKATION-006` (Backend par défaut)
  - **Depends on**: `SLICE-10`
  - **Files**: `skill/invokation/cli.py`, `tests/support.py`, `tests/test_ask.py`, `skill/SKILL.md`, `README.md`
  - **TDD Mode**: `strict`
  - **Verification**: `python3 -m unittest discover -s tests -v && ruff check . && ruff format --check .`
  - **Commit**: `feat(invokation): default to agy, overridable with INVOKATION_BACKEND`
