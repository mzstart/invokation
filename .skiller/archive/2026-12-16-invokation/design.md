# Design: Skill `/invokation`

## Architecture & Interfaces (`architect`)

```text
SKILL.md (A)
  │  écrit message.md (et résumé.md si code 6)
  ▼
python3 <skill>/invokation ask --mode M [--backend B] [--model X] [--read]
                               [--message T | --message-file F] [--summary S]
                               [--continue EXCHANGE] [--budget N] [--timeout SEC]
                               [--transcript PATH | --context FILE]
  │
  ├─ transcript.locate(env, override) -> Path                  (REQ-001, code 5)
  ├─ transcript.render(path) -> str                             (REQ-002)
  ├─ transcript.fit(text, budget, summary) -> str               (REQ-004, code 6)
  ├─ transcript.account(text, budget) -> str   si --context     (REQ-013, code 6)
  ├─ exchange.load(continue_path) -> Exchange                   (REQ-010/011)
  ├─ prompts.build(mode, context, history, message, final_turn) (REQ-005/011)
  ├─ redact.redact(text) -> (str, int)                          (REQ-003)
  ├─ backends.load() -> dict[str, Backend]; backend.argv(model, read) (REQ-006/007/008)
  ├─ runner.run(argv, stdin, cwd, timeout) -> str               (REQ-008/009, codes 2/3/4)
  └─ exchange.append(path, a_message, b_reply) -> Path          (REQ-010)
  ▼
stdout : en-tête (backend, modèle, mode, secrets masqués, fichier d'échange) + réponse de B
```

Types (stdlib, `dataclasses`) :
- `Backend(name: str, command: list[str], model_args: list[str], read_args: list[str] | None, noread_args: list[str], default_model: str | None)`, avec `argv(model, read) -> list[str]`.
- `Exchange(path: Path, mode: str, backend: str, turns: list[Turn])`, `Turn(speaker: Literal["A","B"], text: str)`, avec `b_turns` comme propriété.
- Codes de sortie (`errors.py`) : `EXIT_OK=0`, `EXIT_USAGE=1`, `EXIT_BACKEND_MISSING=2`, `EXIT_BACKEND_FAILED=3`, `EXIT_TIMEOUT=4`, `EXIT_NO_TRANSCRIPT=5`, `EXIT_TOO_LONG=6`. Une exception `InvokationError(code, message)` est attrapée dans `cli.main`.

Backends fournis (`backends.json`) :
- `gemini` :
  - `command` : `["gemini", "-p", "Réponds à la demande transmise sur l'entrée standard."]` (le contenu de stdin est ajouté à `-p`)
  - `model_args` : `["-m", "{model}"]`
  - `read_args` : `["--approval-mode", "plan"]`
  - `noread_args` : `[]` (dossier temporaire vide)
- `claude` :
  - `command` : `["claude", "-p", "--no-session-persistence"]`
  - `model_args` : `["--model", "{model}"]`
  - `read_args` : `["--tools", "Read,Grep,Glob"]`
  - `noread_args` : `["--tools", ""]`
  - environnement : suppression de `CLAUDECODE` et `CLAUDE_CODE_*` pour l'appel imbriqué ; à confirmer par le test réel de `SLICE-05`

Format du fichier d'échange (lu et écrit par `exchange.py`, analysé grâce à des marqueurs stables) :
```markdown
<!-- invokation mode=debate backend=gemini model=- session=<id> created=<iso> -->
## A — tour 1
...
## B — tour 1
...
```

## Files Expected to Change
- `skill/SKILL.md` : procédure de A
- `skill/invokation/__main__.py` : point d'entrée (même astuce `sys.path` que `apphone`)
- `skill/invokation/cli.py` : `argparse`, sous-commandes `ask`, `transcript`, `backends`
- `skill/invokation/errors.py` : codes de sortie et `InvokationError`
- `skill/invokation/transcript.py` : `locate`, `render`, `fit`
- `skill/invokation/redact.py` : `redact`
- `skill/invokation/backends.py` et `skill/invokation/backends.json` : chargement et fusion des backends, `argv`
- `skill/invokation/runner.py` : `subprocess` avec cwd, délai, kill et environnement
- `skill/invokation/prompts.py` et `skill/invokation/prompts/{participate,debate,debate_final,arbitrate,verify}.md` : consignes des modes
- `skill/invokation/exchange.py` : fichier d'échange
- `tests/test_*.py`, `tests/fakes/{gemini,claude,mistral-cli}`, `tests/fixtures/*.jsonl`
- `README.md`, `GLOSSARY.md`

### Code Placement *(Skiller `codebase-standards.md`)*
- **Feature folder** (`STD-01`) : `skill/invokation/`. Les tests sont dans `tests/` à la racine, comme dans `apphone`, pour que le dossier du skill installé ne contienne que le nécessaire à l'exécution.
- **Bulky static data** (`STD-03`) : les consignes des modes sont dans `prompts/*.md`, les backends fournis dans `backends.json` et les transcriptions d'exemple dans `tests/fixtures/`.
- **Contract source of truth** (`STD-09`) : le schéma d'un backend est défini une seule fois, par le dataclass `Backend` dans `backends.py` (validation au chargement). Le format d'échange est défini une seule fois, dans `exchange.py`.

## Test Seams & Verification Strategy
- **Fausses commandes** : `tests/fakes/gemini`, `claude` et `mistral-cli` sont des scripts Python placés dans le `PATH` du test. Ils enregistrent `argv`, `cwd` et `stdin` dans le fichier indiqué par `FAKE_LOG`, et leur comportement (réponse, code de sortie, attente, sortie vide) se règle par variables d'environnement.
- **Transcriptions** : des fixtures `jsonl` construites sur le format réel observé (`type`, `message.content[]`, `isSidechain`, `isMeta`, blocs `text`, `thinking`, `tool_use` et `tool_result`).
- **Isolation** : `CLAUDE_CONFIG_DIR`, `CLAUDE_CODE_SESSION_ID`, `XDG_CONFIG_HOME` et `XDG_DATA_HOME` pointent vers des dossiers temporaires. Aucune vraie IA n'est appelée dans les tests.
- Les tests passent par `cli.main(argv)` (de bout en bout dans le processus) et par les fonctions pures (`render`, `fit`, `redact`, `argv`).
- **TDD Escape Hatch** : pour `SLICE-05`, uniquement la partie `SKILL.md`. Ce sont des consignes en langage naturel, qu'aucun test automatique ne peut vérifier. Preuve exigée dans `evidence.md` :
  - (a) `python3 skill/invokation backends` réel, avec `gemini ok` et `claude ok` ;
  - (b) un `ask --mode verify` réel avec `gemini` sur une transcription fixture, qui renvoie le code 0 et une réponse non vide ;
  - (c) la même chose avec `claude --model haiku` ;
  - (d) le lien symbolique installé (`ls -l ~/.claude/skills/invokation`) et le frontmatter du skill lu sans erreur.

## Extension : IA hôte autre que Claude Code (REQ-012 à REQ-014)
- `cli.py` : `--context FILE` est mutuellement exclusif avec `--transcript` (groupe argparse), et refusé avec `--summary` (code 1). Avec `--context`, `transcript.locate` n'est pas appelé.
- `transcript.account(text, budget) -> str` : ajoute le titre « ### Compte rendu de la conversation, rédigé par A » (sous le titre « ## Conversation… » de `prompts.build`) ; code 6 si le texte dépasse le budget. Le masquage se fait comme avant, sur le prompt entier.
- `transcript.locate` : sans `CLAUDE_CODE_SESSION_ID`, le message du code 5 cite `--context`.
- `SKILL.md` : analyse `/invokation <backend> [mode] [question]` et choisit la source du contexte d'après `CLAUDE_CODE_SESSION_ID`. Le dossier du CLI est celui de `SKILL.md`. Aucune syntaxe propre à Claude Code.
- Installation dans agy : `ln -s <repo>/skill ~/.gemini/config/skills/invokation`, à côté des skills skiller déjà liés à cet endroit.
- **TDD Escape Hatch** (`SLICE-08`, `SKILL.md` seulement). Preuves :
  - (a) le lien agy, et l'apparition du skill dans agy ;
  - (b) un vrai `agy -p "/invokation claude …"`, dont l'issue est consignée telle quelle (réussite, ou blocage par le bac à sable ou les permissions) ;
  - (c) un vrai `ask --context` depuis le shell avec `--backend agy`.

## Extension : dialogue A ↔ B (REQ-011, REQ-012)

- **CLI** : `--max-turns N` (constante `MAX_TURNS = 5`) remplace `DEBATE_TURNS`, pour tous les modes.
  - `_previous` refuse un échange qui a déjà `N` tours de B.
  - `turn = len(previous.b_turns) + 1`, ou 1 pour un nouvel échange.
  - Un `--continue` sans message donne le code 1, même en `verify`.
- **Prompt** : `prompts.build(mode, context, message, history, turn, max_turns)` assemble :
  - la consigne du mode ;
  - `final.md` si `turn == max_turns`, sinon `dialogue.md` (consigne `[FIN]`) ;
  - la ligne « Tour n sur N au plus » ;
  - puis la conversation, l'historique et le message.
  - `debate_final.md` est remplacé par `final.md`, de formulation générale.
- **Fin signalée par B** : `prompts.end_marker(reply) -> tuple[str, bool]` retire une dernière ligne non vide égale à `[FIN]`.
  - La réponse sans marqueur est enregistrée et affichée.
  - Une ligne `[invokation] B a mis fin au dialogue ([FIN]).` est ajoutée.
  - La ligne d'en-tête porte `· tour n/N`.
- **En-tête du fichier d'échange** : inchangé. Le plafond n'y est pas stocké, et A repasse le même `--max-turns` à chaque appel.
- **`SKILL.md`** : la section « Debate: two rounds » devient « Dialogue ».
  - A écrit dans le chat chaque message envoyé à B, puis cite chaque réponse de B.
  - A répond avec `--continue` sans attendre l'utilisateur.
  - A s'arrête sur `[FIN]`, s'il est d'accord et n'a plus rien de neuf, au plafond ou sur un échec, puis écrit sa synthèse.
- **TDD** :
  - `SLICE-09` est en mode strict (tests dans `tests/test_ask.py`, faux backend).
  - `SLICE-10` est en escape-hatch, avec deux preuves réelles :
    - (d) `claude -p "/invokation agy …"` imbriqué, avec un journal des arguments montrant un `ask` puis au moins un `ask --continue` sur le même fichier, et la sortie montrant l'alternance A/B puis la synthèse ;
    - (e) `agy -p "/invokation claude …"`, même contrôle.
