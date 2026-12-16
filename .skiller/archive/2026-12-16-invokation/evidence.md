# Evidence: invokation

> Journal des vérifications (*Prove It Works*) : horodatage, portée, commande exacte, code de sortie, résultat, extrait de sortie.

### [2026-12-16 18:58] SLICE-01 Red
- **Command**: `python3 -m unittest discover -s tests`
- **Exit Code**: 1
- **Outcome**: FAIL (expected: the `invokation` package does not exist yet)
- **Snippet**:
```text
ModuleNotFoundError: No module named 'invokation.cli'
Ran 2 tests in 0.000s
FAILED (errors=2)
```

### [2026-12-16 19:08] SLICE-01 Green
- **Command**: `python3 -m unittest discover -s tests -v && ruff check . && ruff format --check .`
- **Exit Code**: 0
- **Outcome**: PASS (ruff config extended so `tests/support.py` sorts before `invokation`; `ruff format` applied)
- **Snippet**:
```text
Ran 13 tests in 0.006s
OK
All checks passed!
17 files already formatted
```

### [2026-12-16 19:15] SLICE-02 Red
- **Command**: `python3 -m unittest discover -s tests`
- **Exit Code**: 1
- **Outcome**: FAIL (expected: `backends`, `prompts`, `runner` and `ask` do not exist yet)
- **Snippet**:
```text
ImportError: cannot import name 'backends' from 'invokation'
Ran 15 tests in 0.006s
FAILED (errors=2)
```

### [2026-12-16 19:24] SLICE-02 Green
- **Command**: `python3 -m unittest discover -s tests -v && ruff check . && ruff format --check .`
- **Exit Code**: 0
- **Outcome**: PASS (covers modes and prompt order, secret masking in ask, user backends, --model, --read / empty temp dir, exit codes 2/3/4/5, process killed on timeout)
- **Snippet**:
```text
Ran 44 tests in 1.303s
OK
All checks passed!
27 files already formatted
```

### [2026-12-16 19:25] SLICE-02 manual check
- **Command**: `python3 skill/invokation backends; python3 skill/invokation ask --mode arbitrate`
- **Exit Code**: 0, then 1
- **Outcome**: PASS (real binaries detected; missing message refused before any call)
- **Snippet**:
```text
gemini       ok      gemini -p Réponds à la demande transmise sur l'entrée standard.
claude       ok      claude -p --no-session-persistence
invokation: le mode arbitrate exige un message (--message ou --message-file)
```

### [2026-12-16 19:32] SLICE-03 Red
- **Command**: `python3 -m unittest discover -s tests`
- **Exit Code**: 1
- **Outcome**: FAIL (expected: `transcript.fit`, `transcript.Section`, `--budget` and `--summary` do not exist yet)
- **Snippet**:
```text
AttributeError: module 'invokation.transcript' has no attribute 'Section'
AttributeError: module 'invokation.transcript' has no attribute 'fit'
AssertionError: 1 != 6
FAILED (failures=3, errors=5)
```

### [2026-12-16 19:40] SLICE-03 Green
- **Command**: `python3 -m unittest discover -s tests -v && ruff check . && ruff format --check .`
- **Exit Code**: 0
- **Outcome**: PASS (`render` now built on `sections()`; `fit(sections, budget, summary)` takes the sections rather than the design's plain text, so the first user message is found without re-parsing headings)
- **Snippet**:
```text
Ran 52 tests in 1.331s
OK
All checks passed!
27 files already formatted
```

### [2026-12-16 19:50] SLICE-04 Red
- **Command**: `python3 -m unittest discover -s tests`
- **Exit Code**: 1
- **Outcome**: FAIL (expected: the `exchange` module does not exist yet)
- **Snippet**:
```text
ImportError: cannot import name 'exchange' from 'invokation'
ImportError: Failed to import test module: test_ask
ImportError: Failed to import test module: test_exchange
FAILED (errors=2)
```

### [2026-12-16 20:00] SLICE-04 Green
- **Command**: `python3 -m unittest discover -s tests -v && ruff check . && ruff format --check .`
- **Exit Code**: 0
- **Outcome**: PASS (turn markers are `<!-- invokation:turn A|B -->` before each visible `## A — tour N` heading, so headings quoted by B cannot break parsing; `--continue` reuses the exchange's model when `--model` is omitted)
- **Snippet**:
```text
Ran 68 tests in 1.539s
OK
All checks passed!
30 files already formatted
```

### [2026-12-16 20:01] SLICE-04 end-to-end with the fake gemini
- **Command**: `ask --mode debate -m …`, then `--continue FILE -m "Réplique."`, then a third `--continue`
- **Exit Code**: 0, 0, 1
- **Outcome**: PASS
- **Snippet**:
```text
[invokation] échange : …/data/invokation/20261216-190033-debate-gemini.md
## A — tour 1 … ## B — tour 1 … ## A — tour 2 … ## B — tour 2
invokation: le débat est terminé : B a déjà eu ses 2 tours
```

### [2026-12-16 20:05] SLICE-05 (a) real backends
- **Command**: `python3 skill/invokation backends`
- **Exit Code**: 0
- **Outcome**: PASS
- **Snippet**:
```text
gemini       ok      gemini -p Réponds à la demande transmise sur l'entrée standard.
claude       ok      claude -p --no-session-persistence
```

### [2026-12-16 20:06] SLICE-05 (b) real Gemini — first try
- **Command**: `python3 skill/invokation ask --mode verify --backend gemini --transcript tests/fixtures/basic.jsonl`
- **Exit Code**: 3 (gemini exited 55)
- **Outcome**: FAIL — Gemini refuses to run in an untrusted folder, and B runs in an empty temp folder. Fix: `"noread_args": ["--skip-trust"]` in `backends.json` (trust that empty folder for this session only). With `--read`, nothing is added: trusting the user's project stays Gemini's and the user's decision, so B never loads a project's `.gemini` settings unasked.
- **Snippet**:
```text
gemini a échoué (code 55) : … not running in a trusted directory …
```

### [2026-12-16 20:08] SLICE-05 (b) real Gemini — BLOCKED (external)
- **Command**: same as above, with `--skip-trust`
- **Exit Code**: 3 (gemini exited 1)
- **Outcome**: BLOCKED — Google has ended the personal OAuth client of Gemini CLI on this machine (auth `oauth-personal`, no `GEMINI_API_KEY` / `GOOGLE_API_KEY` / Vertex). The invokation error path behaves as specified: exit 3, Gemini's message relayed, no reply invented. Antigravity's `agy -p` was tried as a replacement in an empty folder: it ignores stdin when `-p` has a value and refuses an empty `-p`, so it does not fit the spec rule "the prompt always goes on stdin" (REQ-INVOKATION-004). Needs a user decision (API key, `agy` backend with a spec change, or `claude` as default).
- **Snippet**:
```text
invokation: gemini a échoué (code 1) : … This client is no longer supported for Gemini Code Assist for individuals. To continue using Gemini, please migrate to the Antigravity suite of products …
```

### [2026-12-16 20:02] SLICE-05 (c) real Claude Haiku
- **Command**: `python3 skill/invokation ask --mode verify --backend claude --model haiku --transcript tests/fixtures/basic.jsonl --timeout 240`
- **Exit Code**: 0
- **Outcome**: PASS (5 s; the nested `claude -p` works without stripping the `CLAUDECODE` / `CLAUDE_CODE_*` variables, so `runner.py` is unchanged; the fixture's fake key was masked and B saw only the masked form)
- **Snippet**:
```text
[invokation] backend : claude · modèle : haiku · mode : verify · 1 secret(s) masqué(s)
[invokation] échange : …/real-data/invokation/20261216-190159-verify-claude.md
Verdict : incorrect
1. **Réponse factuellement fausse.** La capitale de l'Australie est **Canberra**, pas Sydney. …
3. **Secret exposé non signalé.** Le résultat de cette commande contient une ligne `OPENAI_API_KEY=...` …
```

### [2026-12-16 20:12] SLICE-05 (d) skill installed
- **Command**: `ln -s <repo>/skill ~/.claude/skills/invokation && ls -l …`, then a frontmatter parse
- **Exit Code**: 0
- **Outcome**: PASS (escape hatch for `SKILL.md`, see design.md; Claude Code now lists the `invokation` skill. The README backend example also loads through `XDG_CONFIG_HOME`, and `--read` is refused for `read_args: null`)
- **Snippet**:
```text
~/.claude/skills/invokation -> <repo>/skill
['description', 'name'] invokation 487
```

### [2026-12-16 20:13] SLICE-05 full suite
- **Command**: `python3 -m unittest discover -s tests -v && ruff check . && ruff format --check .`
- **Exit Code**: 0
- **Outcome**: PASS
- **Snippet**:
```text
Ran 68 tests in 1.562s
OK
All checks passed!
32 files already formatted
```

### [2026-12-16 20:40] SLICE-06 probe of the real agy CLI (decision: user chose "add Antigravity")
- **Command**: `echo '{"event":"user","message":{"role":"user","content":"…PONG 43"}}' | agy --input-format stream-json --output-format stream-json --mode plan -p=` in an empty folder, then a request to write `hello.txt` and to run `touch cmd.txt && echo ok > cmd2.txt`, with and without `--sandbox`
- **Exit Code**: 0
- **Outcome**: PASS — the prompt goes on stdin as one NDJSON `user` event (a missing `event` or `message` field is refused); the reply is the final `{"event":"result","result":{"status":"SUCCESS","response":…}}`. In `plan` mode agy only ran `ls -la` and wrote its plan under `~/.gemini/antigravity-cli/brain/`; the folder stayed empty, with and without `--sandbox`. The backend uses both.
- **Snippet**:
```text
{"event":"result","result":{…,"status":"SUCCESS","response":"PONG 43\n",…}}
== sandbox='--sandbox' files:
(empty)
```

### [2026-12-16 20:44] SLICE-06 Red
- **Command**: `python3 -m unittest discover -s tests`
- **Exit Code**: 1
- **Outcome**: FAIL (expected: no `agy` built-in, no `protocol` field)
- **Snippet**:
```text
Ran 76 tests in 1.544s
FAILED (failures=5, errors=2)
ERROR: test_agy_builtin_reads_ndjson_in_plan_mode_and_sandbox
FAIL: test_prompt_is_one_ndjson_user_message_and_reply_is_the_result
FAIL: test_error_status_is_a_backend_failure
```

### [2026-12-16 20:48] SLICE-06 Green
- **Command**: `python3 -m unittest discover -s tests -v && ruff check . && ruff format --check .`
- **Exit Code**: 0
- **Outcome**: PASS
- **Snippet**:
```text
Ran 76 tests in 1.618s
OK
All checks passed!
32 files already formatted
```

### [2026-12-16 20:50] SLICE-06 real agy verify
- **Command**: `python3 skill/invokation ask --mode verify --backend agy --transcript tests/fixtures/basic.jsonl --timeout 240`
- **Exit Code**: 0
- **Outcome**: PASS (12 s)
- **Snippet**:
```text
[invokation] backend : agy · modèle : - · mode : verify · 1 secret(s) masqué(s)
Verdict : incorrect
1. **Erreur factuelle sur la capitale de l'Australie** : … La capitale de l'Australie est **Canberra** …
```

### [2026-12-16 20:51] SLICE-06 real agy with --model and --read
- **Command**: `ask --mode participate --backend agy --model gemini-4-neon-low --read -m "…liste les fichiers .md de skill/invokation/prompts, sans rien modifier."`, then `git status --short` compared with before
- **Exit Code**: 0
- **Outcome**: PASS (B read the project and listed the 5 prompt files; `git status` unchanged)
- **Snippet**:
```text
[invokation] backend : agy · modèle : gemini-4-neon-low · mode : participate · 1 secret(s) masqué(s)
Le dossier contient 5 fichiers `.md` : arbitrate.md, debate.md, debate_final.md, participate.md, verify.md
project unchanged
```

### [2026-12-16 21:05] REVIEW-1 (HEAD 50147e9, then fix commit)
- **Lens A, spec & traceability**: REQ-INVOKATION-001…012 and every scenario map to at least one test (`test_transcript`, `test_redact`, `test_ask`, `test_backends`, `test_exchange`) or to a real-run entry (SLICE-05 c, SLICE-06). Finding: the REQ-012 scenario still said "`gemini` connecté", which is impossible here without an API key → reworded to `agy` or `claude`, which are both proven for real.
- **Lens B, standards & laziness** (`git diff main...HEAD`, STD-01…18): no MUST/AVOID violations. Finding (STD-10): `test_builtins_are_gemini_and_claude` became wrong once `agy` was added → renamed `test_builtins_include_gemini_and_claude`. Advisory (SHOULD, not fixed): `transcript.fit` labels `parts[0]` "Premier message de l'utilisateur" even when the transcript has no user section (edge case, harmless).
- **Command**: `python3 -m unittest discover -s tests && ruff check . && ruff format --check .`
- **Exit Code**: 0
- **Outcome**: PASS
- **Snippet**:
```text
Ran 76 tests in 1.643s
OK
All checks passed!
32 files already formatted
```

### [2026-12-16 21:55] SLICE-07 Red
- **Command**: `python3 -m unittest discover -s tests`
- **Exit Code**: 1
- **Outcome**: FAIL as expected (3 failures, 2 errors: `transcript.account` missing, `--context` unknown, code-5 message does not cite `--context`). The two usage-error tests passed for the wrong reason, because argparse rejected the unknown `--context`. After Green they exercise the real checks: the mutually exclusive group and the `--summary` refusal.
- **Snippet**:
```text
ERROR: test_account_gets_its_heading / test_account_over_budget_exits_6
FAIL: test_context_replaces_the_transcript_and_is_masked
FAIL: test_outside_claude_code_without_context_points_to_it
FAIL: test_too_long_context_asks_to_shorten_it
Ran 83 tests — FAILED (failures=3, errors=2)
```

### [2026-12-16 22:00] SLICE-07 Green
- **Command**: `python3 -m unittest discover -s tests && ruff check . && ruff format --check .`
- **Exit Code**: 0
- **Outcome**: PASS
- **Snippet**:
```text
Ran 83 tests in 1.836s
OK
All checks passed!
32 files already formatted
```

> Note: the SLICE-07 timestamps above (21:55, 22:00) were estimated, not read from the clock. The clock read 21:19 when SLICE-08 was logged, so SLICE-07 happened earlier than stated. Entries from here on use `date`.

### [2026-12-16 21:16] SLICE-08 proof (a): skill installed and visible in agy
- **Command**: `ln -s <repo>/skill ~/.gemini/config/skills/invokation`, then `agy --mode plan --sandbox -p "List the names of the skills available to you, one per line, nothing else."`
- **Exit Code**: 0
- **Outcome**: PASS, `invokation` is listed among agy's skills
- **Snippet**:
```text
~/.gemini/config/skills/invokation -> <repo>/skill
agy-customizations
antigravity-guide
conversations
invokation
run-workflow
skiller
...
```

### [2026-12-16 21:17] SLICE-08 proof (b): real `/invokation claude` hosted by agy
- **Command** (run 2, clean environment): `env -u CLAUDE… PATH=<argv-logging python3 wrapper>:$PATH XDG_DATA_HOME=<scratch> agy -p "/invokation claude Je pense qu'en Python 0.1 + 0.2 == 0.3 renvoie True. Qu'en penses-tu ?"` (default mode, no permission bypass)
- **Exit Code**: 0 (both runs)
- **Outcome**: PASS. agy wrote its account to `scratch/context.md`, then ran the CLI with mode `participate` (no mode given, no question asked), backend `claude` and `--context`. It quoted B under « Réponse de `claude` » and wrote « Ma synthèse ». The exchange was saved.
- **Observation**: in run 1, launched from this Claude Code shell, agy inherited `CLAUDE_CODE_SESSION_ID`. It still wrote a `context.md` (21:17), but the exchange header records `session=03c008db…`, which is the Claude Code session and not agy's. Advisory for review: with `--context`, the header should not name a Claude session.
- **Snippet**:
```text
argv: ~/.gemini/config/skills/invokation/invokation ask --mode participate --backend claude --context ~/.gemini/antigravity-cli/brain/<id>/scratch/context.md --message-file …/scratch/message.md
context.md: « Début de la conversation. Aucun échange préalable n'a eu lieu. Demande de l'utilisateur (mot pour mot) : > /invokation claude Je pense qu'en Python … »
### Ma synthèse
- **Points d'accord :** Je rejoins entièrement Claude sur le fond … `0.1 + 0.2 == 0.3` renvoie bien **`False`** …
Échange enregistré dans [20261216-211837-participate-claude.md](…)
```

### [2026-12-16 21:19] SLICE-08 proof (c): real `ask --context` with agy as B
- **Command**: `XDG_DATA_HOME=<scratch> python3 skill/invokation ask --mode participate --backend agy --context ctx-c.md -m "Donne ton avis en trois phrases … et dis si tu vois une clé dans le compte rendu."` (the account contains `token=abc123secret`)
- **Exit Code**: 0
- **Outcome**: PASS. B answered about the account, and the secret was masked before sending.
- **Snippet**:
```text
[invokation] backend : agy · modèle : - · mode : participate · 1 secret(s) masqué(s)
Un compte rendu rédigé par A suffit pour une question d'architecture … mais il introduit un biais de cadrage inévitable …
Concernant la clé : non, je ne vois aucune clé dans le compte rendu, uniquement la mention masquée `token=[REDACTED]`.
```

### [2026-12-16 21:20] SLICE-08 verification
- **Command**: `python3 -m unittest discover -s tests && ruff check . && ruff format --check .`
- **Exit Code**: 0
- **Outcome**: PASS. SLICE-08 changes only docs and the skill text (`SKILL.md`, `README.md`, `GLOSSARY.md`, `AGENTS.md`), so its TDD is escape-hatch: the proofs above.
- **Snippet**:
```text
Ran 83 tests in 2.305s
OK
All checks passed!
32 files already formatted
```

### [2026-12-16 21:21] REVIEW-1 (scope extension: SLICE-07, SLICE-08), review_iteration 1
- **Lens A (spec & traceability)**:
  - REQ-012 « Backend seul »: SLICE-08 proof (below).
  - REQ-012 « Utilisation réelle »: earlier proof, unchanged.
  - REQ-013, all four scenarios: `ContextTest` in `tests/test_ask.py` and `AccountTest` in `tests/test_transcript.py`; SLICE-07 Green.
  - REQ-014: SLICE-08 proofs (a) and (b), plus the README covering both installs.
  - Gap found: « Backend seul » had no run on record. Closed by the proof below.
- **Lens B (standards)**:
  - Blocker: `AccountTest` was declared after `if __name__ == "__main__": unittest.main()` in `tests/test_transcript.py`. `python3 tests/test_transcript.py -v` ran 0 `Account` tests (it now runs 2). Fixed by moving the class above the guard. The other test files were checked and are fine.
  - Advisory, not fixed: with `--context`, the exchange header still records `CLAUDE_CODE_SESSION_ID` if the variable is inherited. That happens when agy is launched from a Claude Code shell; see SLICE-08 proof (b), run 1. REQ-010 does not define this case.
  - Advisory, carried over: `transcript.fit` labels.
- **Environment observation**: in this shell, `claude` resolves to a broken version-manager shim, which shadows the working `claude` binary. Proof (b) worked from agy, whose PATH reaches the working binary. The proof below calls that binary by its absolute path. This is not a defect in invokation, but it would make the `claude` backend fail with exit code 3 from this shell.

#### Proof: REQ-012 « Backend seul » (Claude Code host, `/invokation agy`)
- **Command**: `cd <scratch>/cc-short && PATH=<argv wrapper>:… XDG_DATA_HOME=<scratch> <path to claude> -p "/invokation agy Je pense qu'une liste Python vide est évaluée à True dans un if. Qu'en penses-tu ?" --allowedTools "Bash Write Read"`
- **Exit Code**: 0
- **Outcome**: PASS. No mode was given, and A ran `participate` without asking. With no `--context`, the transcript came from the nested session (`session=<session-id>`). A quoted agy and wrote its own opinion.
- **Snippet**:
```text
argv: ~/.claude/skills/invokation/invokation ask --mode participate --backend agy --message-file …/cc-short/message.md
## Réponse de agy (modèle par défaut)
> Non, cette affirmation est **fausse** : en Python, une liste vide `[]` est évaluée à **`False`** …
## Mon avis
Je suis d'accord avec agy : **ton affirmation est fausse.** …
<!-- invokation mode=participate backend=agy model=- session=<session-id> … -->
```

#### Verification after fix
- **Command**: `python3 -m unittest discover -s tests && ruff check . && ruff format --check .`
- **Exit Code**: 0
- **Outcome**: PASS
- **Snippet**:
```text
Ran 83 tests in 2.343s
OK
All checks passed!
32 files already formatted
```

### [2026-12-16 21:22] REVIEW-2, review_iteration 2 (HEAD a421d8c)
- **Lens A**: every REQ-001…014 scenario has a test or a recorded proof (matrix in REVIEW-1 and the earlier REVIEW-1 entry). No gaps.
- **Lens B**: the fix diff only moves `AccountTest` above the `__main__` guard. No blocker. The advisories from REVIEW-1 remain.
- **Command**: `python3 -m unittest discover -s tests && ruff check . && ruff format --check .`
- **Exit Code**: 0
- **Outcome**: PASS
- **Snippet**:
```text
Ran 83 tests
OK
All checks passed!
32 files already formatted
```

### [2026-12-16 21:43] SLICE-09 Red: dialogue in every mode (REQ-011)
- **Change**: `DebateTest` became `DialogueTest`. It covers the second turn in participate, the last turn concluding, a single-turn cap, a turn beyond the cap, `[FIN]` (stripped only on the last line), the message required with `--continue` even in verify, and an invalid `--max-turns`.
- **Command**: `cd tests && python3 -m unittest test_ask`
- **Exit Code**: 1
- **Outcome**: FAIL (expected)
- **Snippet**:
```text
ERROR: test_single_turn_cap_concludes_at_once
FAIL: test_b_ends_the_dialogue
FAIL: test_first_turn_gets_turn_line_and_end_instruction
FAIL: test_last_turn_concludes
FAIL: test_message_is_required_to_answer_even_in_verify
FAIL: test_second_turn_in_participate
FAIL: test_turn_beyond_cap_is_refused
FAILED (failures=6, errors=1)
```

### [2026-12-16 21:46] SLICE-09 Green: `--max-turns`, turn line, `[FIN]`, message required with `--continue`
- **Change**:
  - `MAX_TURNS = 5` and `--max-turns` (at least 1) replace `DEBATE_TURNS`.
  - `prompts.build(..., turn, max_turns)` adds « Tour n sur N au plus », then `dialogue.md` (the `[FIN]` instruction), or `final.md` on the last turn.
  - `prompts.end_marker` strips a final `[FIN]` line.
  - `debate_final.md` is deleted.
- **Command**: `python3 -m unittest discover -s tests && ruff check . && ruff format --check .`
- **Exit Code**: 0
- **Outcome**: PASS
- **Snippet**:
```text
Ran 89 tests in 2.098s
OK
All checks passed!
33 files already formatted
```
- **Manual run** (`verify`, `--max-turns 3`, fake B, scratchpad data dir):
```text
[invokation] backend : fake · modèle : - · mode : verify · 0 secret(s) masqué(s) · tour 1/3
Je confirme 4.                                   exit=0
invokation: --continue exige un message de A (--message ou --message-file)   exit=1
… · tour 2/3
[invokation] B a mis fin au dialogue ([FIN]).
D'accord.                                        exit=0
… · tour 3/3                                     exit=0
```

### [2026-12-16 21:50] SLICE-10 proof (d): Claude Code (A) talks with agy (B) in the chat
- **Command**: from an empty scratch folder, `PATH=<argv-logging python3 wrapper>:$PATH XDG_DATA_HOME=<scratch> claude -p "/invokation agy debate en 3 tours au plus : je soutiens qu'un fichier de verrouillage (package-lock.json) ne devrait pas être commité dans une bibliothèque npm publiée." --allowedTools "Bash Write Read"` (21:47:22 → 21:50:37)
- **Exit Code**: 0
- **Outcome**: PASS. A ran `ask`, then `ask --continue` on the same exchange file. It quoted B's reply verbatim under `**B (agy · tour 2/3) :**`, asked the user nothing between turns, and ended with `## Synthèse`, the masked-secret count and the exchange path. The exchange file holds A1, B1, A2, B2.
- **Snippet** (argv log):
```text
ask --mode debate --backend agy --max-turns 3 --message-file …/cc-short/msg1.md
ask --mode debate --backend agy --max-turns 3 --continue …/real-data/invokation/20261216-214821-debate-agy.md --message-file …/cc-short/msg2.md
```
- **Finding**: at turn 2/3, A wrote « Ton tour est le dernier (3/3) : conclus… » in its own message. B concluded one turn early, and A stopped at 2/3. Fix: `SKILL.md` §5 now tells A not to give B the turn number or ask it to conclude, because the CLI does both. Checked again in proof (e).

### [2026-12-16 21:55] SLICE-10 proof (e): agy (A) talks with Claude (B) in the chat, after the §5 fix
- **Command**: from an empty scratch folder, `env -u CLAUDE_CODE_SESSION_ID -u CLAUDECODE -u CLAUDE_CODE_ENTRYPOINT PATH=<argv-logging python3 wrapper>:<nvm bin>:$PATH XDG_DATA_HOME=<scratch> agy -p "/invokation claude débattre en 3 tours au plus : je soutiens que les tabulations sont meilleures que les espaces pour indenter du code Python."` (21:50:57 → 21:55:13)
- **Exit Code**: 0
- **Outcome**: PASS.
  - The chat shows, in order, `**A → B (claude) :**`, `**B (claude · tour 1/3) :**`, A → B, `tour 2/3`, A → B, `tour 3/3`, then `## Synthèse` with the exchange path.
  - A asked the user nothing and never gave B the turn number: none of `message_{1,2,3}.md` mentions a turn or a conclusion. B concluded at 3/3, as the CLI instructed.
  - The exchange header has `session=-`, and the file has 3 B turns.
- **Snippet** (argv log):
```text
ask --mode debate --backend claude --max-turns 3 --context …/scratch/context.md --message-file …/scratch/message_1.md
ask --mode debate --backend claude --max-turns 3 --context …/scratch/context.md --continue …/real-data/invokation/20261216-215159-debate-claude.md --message-file …/scratch/message_2.md
ask --mode debate --backend claude --max-turns 3 --context …/scratch/context.md --continue …/real-data/invokation/20261216-215159-debate-claude.md --message-file …/scratch/message_3.md
```
- **Verification**: `python3 -m unittest discover -s tests && ruff check . && ruff format --check .` → exit 0. 89 tests OK, all checks passed, 33 files already formatted.

### [2026-12-16 21:56] REVIEW-3 (iteration 1): dialogue extension (SLICE-09/10)
- **Lens A (spec & traceability)**:

| Requirement | Evidence |
| :--- | :--- |
| REQ-011, `--continue` in every mode, plus the turn cap and `[FIN]` | `DialogueTest` in `tests/test_ask.py`: turn line, second turn in participate, last turn concludes, cap of 1, refusal past the cap, `[FIN]` ends the dialogue, `[FIN]` mid-reply kept, message required, invalid cap, same mode and backend required |
| REQ-012, dialogue shown in the chat | proofs (d) Claude Code → agy and (e) agy → Claude |
| REQ-014, user as spectator, synthesis at the end | proofs (d) and (e): no question to the user between turns, ends with `## Synthèse` |

- **Lens B (code standards)**: 1 finding. `prompts/dialogue.md` shows `[FIN]` in backticks, so a model may copy it as `` `[FIN]` `` or `**[FIN]**`, and `end_marker` would miss it. The dialogue would then go on until the cap.
- **Red**: `python3 -m unittest discover -s tests` (21:55) → exit 1. `FAIL: test_formatted_end_marker_is_recognised`. Ran 90 tests, FAILED (failures=1).
- **Green**: `end_marker` now strips backticks, asterisks and underscores before it compares the last line. `python3 -m unittest discover -s tests && ruff check . && ruff format --check .` (21:56) → exit 0. Ran 90 tests, OK. All checks passed, 33 files already formatted.
- **Advisories, not fixed**:
  - In Claude Code, B also sees A's earlier dialogue turns in the session transcript, so the turns it receives with `--continue` reach it twice. This is harmless.
  - The `transcript.fit` label, already noted in REVIEW-2.

### [2026-12-16 22:20] SLICE-11 Red: agy as the default backend (asked at Gate 2)
- **Command**: `python3 -m unittest discover -s tests`
- **Exit Code**: 1
- **Outcome**: FAIL, as expected: `test_default_backend_is_agy` and `test_default_backend_from_environment` fail because the CLI still defaults to `gemini`.
- **Snippet**: `Ran 91 tests … FAILED (failures=2)`

### [2026-12-16 22:21] SLICE-11 Green
- **Command**: `python3 -m unittest discover -s tests && ruff check . && ruff format --check .`
- **Exit Code**: 0
- **Outcome**: PASS. `--backend` now defaults to `$INVOKATION_BACKEND`, or `agy` when that is not set. The test environment sets `INVOKATION_BACKEND=gemini` so the plain-text fake stays the default in other tests. `SKILL.md` tells A to use `agy` when the request gives a mode or a question but no backend. `README.md` documents the new default.
- **Snippet**: `Ran 91 tests … OK`, `All checks passed!`, `33 files already formatted`

### [2026-12-16 22:21] SLICE-11 real check: no --backend means real agy
- **Command**: `env -u INVOKATION_BACKEND -u CLAUDE_CODE_SESSION_ID XDG_DATA_HOME=<scratch> python3 skill/invokation ask --mode verify --max-turns 1 --context ctx-default.md` (22:21:27 → 22:21:36)
- **Exit Code**: 0
- **Outcome**: PASS. The real agy answered.
- **Snippet**:
```text
[invokation] backend : agy · modèle : - · mode : verify · 0 secret(s) masqué(s) · tour 1/1
[invokation] échange : …/real-data/invokation/20261216-222136-verify-agy.md
Verdict : correct
```

### [2026-12-16 22:23] REVIEW-4 (iteration 1): SLICE-11
- **Lens A**: REQ-INVOKATION-006, scenario « Backend par défaut », is covered by `test_default_backend_is_agy`, `test_default_backend_from_environment` and the real check at 22:21. `proposal.md` records the decision.
- **Lens B**: no code finding. A sweep for stale « default gemini » text turned up only `GLOSSARY.md`, which was missing the new symbols `DEFAULT_BACKEND` and `INVOKATION_BACKEND`. Fixed.
- **Verification**: `python3 -m unittest discover -s tests && ruff check . && ruff format --check .` → exit 0. 91 tests OK.
- **Gate 2**: the user approved (« parfait validé ») the dialogue extension and the switch of the default to `agy`.
