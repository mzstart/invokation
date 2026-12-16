# Spec: invokation

> Living spec: the behavior of the `/invokation` skill and its CLI (`skill/`). Introduced by the `invokation` change (`.skiller/archive/2026-12-16-invokation/`).
> Structural keywords (`REQ-INVOKATION-NNN`, `SHALL`/`MUST`, `Given`/`When`/`Then`) stay in English; prose in French.

### REQ-INVOKATION-001: Localiser la transcription de la session
Le système **SHALL** trouver la transcription de la session en cours dans `$CLAUDE_CONFIG_DIR/projects/*/<CLAUDE_CODE_SESSION_ID>.jsonl` (avec `~/.claude` si `CLAUDE_CONFIG_DIR` est absent). L'option `--transcript PATH` **SHALL** remplacer cette recherche.

- **Scenario: Session courante**
  - **Given** `CLAUDE_CODE_SESSION_ID=abc` et un fichier `projects/-x/abc.jsonl` sous `CLAUDE_CONFIG_DIR`
  - **When** on lance `invokation transcript`
  - **Then** c'est ce fichier qui est lu
- **Scenario: Transcription introuvable**
  - **Given** aucune transcription ne correspond à la session, et `--transcript` n'est pas fourni
  - **When** on lance `invokation ask` ou `invokation transcript`
  - **Then** le code de sortie vaut 5, avec un message qui indique le chemin cherché, et rien n'est envoyé à B

### REQ-INVOKATION-002: Rendu de la transcription
Le système **SHALL** produire un texte markdown à partir de la transcription, selon ces règles :
- les messages de l'utilisateur et les réponses texte de A sont gardés en entier ;
- chaque appel d'outil (nom et entrée) et chaque résultat d'outil est tronqué à 2 000 caractères, avec une marque de troncature ;
- sont exclus : le raisonnement (`thinking`), les entrées `isSidechain` et `isMeta`, les blocs `<system-reminder>` et les types d'entrée non reconnus.

- **Scenario: Filtrage**
  - **Given** une transcription qui contient un message utilisateur, un bloc `thinking`, un `tool_use`, un `tool_result` de 5 000 caractères et une réponse texte de A
  - **When** on lance `invokation transcript`
  - **Then** la sortie contient le message utilisateur et la réponse de A en entier, l'appel d'outil, le résultat tronqué à 2 000 caractères avec sa marque, et aucun texte du raisonnement

### REQ-INVOKATION-003: Masquage des secrets
Le système **MUST** remplacer par `[REDACTED]` les secrets reconnus dans tout ce qui part vers B (transcription, message, résumé et historique de débat) : clés `sk-…`, `sk-ant-…`, `ghp_…`, `github_pat_…`, `AKIA…`, `AIza…`, `xox[bpa]-…`, blocs `PRIVATE KEY`, JWT `eyJ….….…`, ainsi que les valeurs de `password|passwd|secret|token|api_key|apikey` suivies de `=` ou `:`. Le nombre de remplacements **SHALL** être affiché.

- **Scenario: Clé dans un résultat d'outil**
  - **Given** une transcription qui contient `OPENAI_API_KEY=sk-abc123def456ghi789jkl`
  - **When** on lance `invokation ask`
  - **Then** le stdin reçu par B contient `[REDACTED]` à la place de la clé et ne contient pas `sk-abc123`, et la sortie indique au moins 1 secret masqué

### REQ-INVOKATION-004: Transcription trop longue
Quand la transcription rendue dépasse le budget (`--budget`, 150 000 caractères par défaut) et que `--summary FILE` n'est pas fourni, le système **SHALL** s'arrêter avec le code 6, sans appeler B, et indiquer combien de caractères du début seraient omis. Avec `--summary FILE`, le contexte envoyé **SHALL** être : le résumé (présenté comme rédigé par A), le premier message utilisateur, puis la plus longue fin de transcription qui tient dans le budget restant.

- **Scenario: Sans résumé**
  - **Given** une transcription de 200 000 caractères et `--budget 150000`
  - **When** on lance `invokation ask --mode participate`
  - **Then** le code de sortie vaut 6, B n'est pas appelé, et le message demande `--summary`
- **Scenario: Avec résumé**
  - **Given** la même transcription et `--summary resume.md`
  - **When** on lance `invokation ask --mode participate --summary resume.md`
  - **Then** B reçoit le résumé, le premier message et la fin de la transcription, et la partie transcription fait au plus 150 000 caractères

### REQ-INVOKATION-005: Modes et construction du prompt
`invokation ask --mode <participate|debate|arbitrate|verify>` **SHALL** envoyer sur le stdin de B, dans cet ordre : la consigne du mode, le contexte (la transcription), l'éventuel historique de débat, puis le message de A (`--message` ou `--message-file`). Le message est obligatoire pour `participate`, `debate` et `arbitrate`, et facultatif pour `verify`, qui porte par défaut sur la dernière réponse de A. La consigne de `arbitrate` **SHALL** demander un verdict explicite ; celle de `verify` **SHALL** demander un verdict parmi `correct`, `partiellement correct` et `incorrect`, avec la liste des problèmes trouvés.

- **Scenario: Vérifier**
  - **Given** une transcription valide et le backend `gemini` (faux binaire)
  - **When** on lance `invokation ask --mode verify`
  - **Then** le stdin de B commence par la consigne `verify`, puis contient la transcription, et le code de sortie vaut 0, avec la réponse de B sur stdout
- **Scenario: Message manquant**
  - **When** on lance `invokation ask --mode arbitrate` sans message
  - **Then** le code de sortie vaut 1 (erreur d'utilisation)

### REQ-INVOKATION-006: Backends configurables
Le système **SHALL** charger les backends fournis (`gemini`, `claude`, `agy`) depuis `backends.json`, puis ceux de `$XDG_CONFIG_HOME/invokation/backends.json`, qui ajoutent ou remplacent des entrées. Un backend décrit `command` (liste), `model_args` (avec `{model}`), `read_args`, `noread_args`, `default_model` (facultatif) et `protocol` (facultatif). Le prompt passe toujours par stdin. Avec `protocol: "text"` (défaut), stdin reçoit le prompt brut et la réponse est la sortie standard. Avec `protocol: "agy-stream-json"` (Antigravity CLI), stdin reçoit une ligne NDJSON `{"event":"user","message":{"role":"user","content":PROMPT}}` et la réponse est le champ `response` du dernier événement `result` de la sortie ; un statut autre que `SUCCESS`, une absence d'événement `result` ou une réponse vide donnent le code 3. Le backend `agy` tourne en `--mode plan --sandbox`. `--backend` choisit le backend ; sans lui, c'est la valeur de la variable `INVOKATION_BACKEND`, sinon `agy`, et `invokation backends` liste les backends avec leur disponibilité dans le `PATH`.

- **Scenario: Backend utilisateur**
  - **Given** un `backends.json` utilisateur qui déclare `mistral` avec `command: ["mistral-cli","run"]`
  - **When** on lance `invokation ask --backend mistral --mode participate --message "Q"`
  - **Then** `mistral-cli run` est exécuté avec le prompt sur stdin
- **Scenario: Antigravity (agy)**
  - **Given** un faux `agy` qui renvoie un événement `result` `SUCCESS` avec `response: "R"`
  - **When** on lance `invokation ask --backend agy --mode verify`
  - **Then** stdin contient une seule ligne NDJSON dont `message.content` est le prompt, la sortie affiche `R` et l'échange enregistre `R`
- **Scenario: Échec côté agy**
  - **Given** un faux `agy` qui renvoie un événement `result` de statut `ERROR`
  - **When** on lance `invokation ask --backend agy --mode verify`
  - **Then** le code de sortie vaut 3 et le message reprend l'erreur d'agy
- **Scenario: Backend par défaut**
  - **Given** ni `--backend` ni `INVOKATION_BACKEND`
  - **When** on lance `invokation ask --mode verify`
  - **Then** c'est `agy` qui est appelé ; avec `INVOKATION_BACKEND=claude`, c'est `claude`
- **Scenario: Lister**
  - **When** on lance `invokation backends`
  - **Then** chaque backend apparaît avec `ok` ou `absent`

### REQ-INVOKATION-007: Choix du modèle
`--model M` **SHALL** ajouter à la commande les `model_args` du backend, avec `{model}` remplacé par `M`. Sans `--model`, le système utilise `default_model` s'il est défini, et sinon n'ajoute aucun argument de modèle.

- **Scenario: Modèle explicite**
  - **When** on lance `invokation ask --backend claude --model sonnet --mode participate --message Q`
  - **Then** la commande exécutée contient `--model sonnet`

### REQ-INVOKATION-008: Accès en lecture (`--read`)
Sans `--read`, B **SHALL** être exécuté dans un dossier temporaire vide, avec les `noread_args` du backend. Avec `--read`, B **SHALL** être exécuté dans le dossier courant, avec les `read_args` du backend. Si le backend ne définit pas de `read_args`, `--read` **SHALL** échouer avec le code 1, sans appeler B.

- **Scenario: Lecture seule**
  - **When** on lance `invokation ask --read --backend gemini --mode verify` depuis `/projet`
  - **Then** B tourne dans `/projet`, avec `--approval-mode plan`
- **Scenario: Par défaut**
  - **When** on lance `invokation ask --backend gemini --mode verify`
  - **Then** B tourne dans un dossier temporaire vide, ensuite supprimé

### REQ-INVOKATION-009: Échecs de B, jamais masqués
Le système **SHALL** renvoyer un code de sortie distinct pour chaque échec, avec un message en français et sans sortie inventée :
- code 2 : commande du backend absente ;
- code 3 : B termine avec un code non nul (son stderr est affiché, tronqué) ou ne renvoie rien ;
- code 4 : B dépasse `--timeout` (300 s par défaut), et son processus est tué.

- **Scenario: Délai dépassé**
  - **Given** un faux `gemini` qui dort 5 s
  - **When** on lance `invokation ask --timeout 1 ...`
  - **Then** le code de sortie vaut 4 et le processus est tué

### REQ-INVOKATION-010: Sauvegarde des échanges
Chaque `ask` réussi **SHALL** écrire, ou compléter avec `--continue FILE`, un fichier markdown dans `$XDG_DATA_HOME/invokation/` (par défaut `~/.local/share/invokation/`), nommé `YYYYMMDD-HHMMSS-<mode>-<backend>.md`. Le fichier contient les métadonnées (mode, backend, modèle, date, session), le message de A et la réponse de B, mais pas la transcription. Son chemin **SHALL** être affiché.

- **Scenario: Premier appel**
  - **When** un `ask` réussit
  - **Then** un fichier est créé avec un tour `A` et un tour `B`, et son chemin apparaît dans la sortie

### REQ-INVOKATION-011: Dialogue en plusieurs tours (tous les modes)
Dans tous les modes, `--continue FILE` **SHALL** ajouter au prompt l'historique des tours précédents (lu dans FILE et masqué), puis le nouveau message de A. Ce message est alors obligatoire, même en `verify`. `--continue` n'est accepté qu'avec le même mode et le même backend que le fichier.

`--max-turns N` (5 par défaut, au moins 1 ; sinon code 1) **SHALL** plafonner le nombre de réponses de B dans un échange :
- chaque prompt indique à B le numéro du tour et le plafond (« Tour n sur N au plus ») ;
- avant le plafond, B reçoit une consigne : A peut lui répondre, et s'il est d'accord avec A et n'a plus rien de neuf à apporter, il termine sa réponse par une ligne `[FIN]` ;
- au tour qui atteint le plafond, B reçoit à la place la consigne de conclure (accords, désaccords, pourquoi) ;
- un appel au-delà du plafond **SHALL** échouer avec le code 1, sans appeler B.

Quand la dernière ligne non vide de la réponse de B est `[FIN]`, le système **SHALL** retirer cette ligne de la réponse affichée et enregistrée, et le signaler sur une ligne `[invokation]`. La sortie **SHALL** indiquer le tour (`tour n/N`).

- **Scenario: Second tour**
  - **Given** un fichier d'échange `participate` qui contient 1 tour de B
  - **When** on lance `invokation ask --mode participate --continue FILE --message "réponse de A"`
  - **Then** le stdin de B contient le premier tour de A, le premier tour de B, « réponse de A », « Tour 2 sur 5 » et la consigne `[FIN]`, le fichier contient 2 tours de B, et la sortie indique `tour 2/5`
- **Scenario: Dernier tour**
  - **Given** un fichier d'échange qui contient 1 tour de B
  - **When** on lance `invokation ask --mode debate --continue FILE --max-turns 2 --message "réplique"`
  - **Then** le stdin de B contient la consigne de conclure et pas la consigne `[FIN]`
- **Scenario: Au-delà du plafond**
  - **Given** un fichier d'échange qui contient 2 tours de B
  - **When** on lance `invokation ask --continue FILE --max-turns 2 ...`
  - **Then** le code de sortie vaut 1 et B n'est pas appelé
- **Scenario: B met fin au dialogue**
  - **Given** B répond « D'accord avec A. » suivi d'une ligne `[FIN]`
  - **When** un `ask` réussit
  - **Then** la sortie et le fichier contiennent « D'accord avec A. » sans `[FIN]`, et une ligne `[invokation]` indique que B a mis fin au dialogue
- **Scenario: Message obligatoire pour répondre**
  - **When** on lance `invokation ask --mode verify --continue FILE` sans message
  - **Then** le code de sortie vaut 1 et B n'est pas appelé
- **Scenario: Plafond invalide**
  - **When** on lance `invokation ask ... --max-turns 0`
  - **Then** le code de sortie vaut 1 et B n'est pas appelé

### REQ-INVOKATION-012: Procédure de A (`SKILL.md`)
`SKILL.md` **SHALL** guider A de bout en bout :
- comprendre le mode et le backend demandés. Avec `/invokation <backend> [mode] [question]`, un premier argument qui est le nom d'un backend choisit ce backend. Sans mode, le mode est `participate`, sans question à l'utilisateur. B peut être le même modèle que A (par exemple `claude` depuis Claude Code) ;
- choisir la source du contexte. Dans Claude Code (`CLAUDE_CODE_SESSION_ID` défini), la transcription est lue automatiquement. Dans une autre IA hôte (par exemple agy), A rédige un compte rendu de la conversation et le passe avec `--context` (REQ-013) ;
- rédiger le message dans un fichier ;
- lancer le CLI ;
- en cas de code 6, rédiger le résumé du début de session et relancer avec `--summary` ;
- mener le dialogue avec B lui-même, dans tous les modes, sans attendre l'utilisateur entre les tours : écrire dans le chat chaque message qu'il envoie à B, citer chaque réponse de B telle quelle, puis lui répondre avec `--continue` (REQ-011). Il s'arrête quand B termine par `[FIN]`, quand A est d'accord et n'a plus rien de neuf à dire, quand le plafond est atteint, ou sur un échec. L'utilisateur regarde et peut couper à tout moment ;
- écrire à la fin une synthèse distincte (accords, désaccords, ce qui change) ;
- présenter le verdict de `arbitrate` comme un avis ;
- en cas de code 2, 3 ou 4, rapporter l'échec sans jamais inventer la réponse de B.

Le skill **SHALL** se déclencher sur `/invokation` et sur les demandes du type « demande l'avis de Gemini/Claude », « fais vérifier par une autre IA », « débats avec… », « fais trancher par… ».

- **Scenario: Backend seul**
  - **Given** le skill installé dans Claude Code
  - **When** l'utilisateur tape `/invokation agy`
  - **Then** A lance `ask --mode participate --backend agy` sans demander le mode, puis cite la réponse de B et écrit sa synthèse
- **Scenario: Dialogue dans le chat**
  - **Given** le skill installé dans Claude Code, avec `agy` connecté
  - **When** l'utilisateur tape `/invokation agy <question>`
  - **Then** A lance `ask`, puis au moins un `ask --continue` sur le même fichier ; chaque message de A et chaque réponse de B apparaissent dans le chat, dans l'ordre ; A ne demande rien à l'utilisateur entre les tours et termine par sa synthèse
- **Scenario: Utilisation réelle**
  - **Given** le skill installé et un backend connecté (`agy` ou `claude` ; `gemini` exige une clé API)
  - **When** l'utilisateur tape `/invokation verify`
  - **Then** A lance le CLI, affiche la réponse citée de B, puis sa synthèse

### REQ-INVOKATION-013: Contexte rédigé par A (`--context FILE`)
Le système **SHALL** accepter `--context FILE` à la place de la transcription. Le contenu du fichier remplace la transcription. B le reçoit sous le titre « Compte rendu de la conversation, rédigé par A », pour savoir que ce n'est pas le verbatim. Ce contenu passe par le masquage (REQ-003) et par le budget : au-delà de `--budget`, le système s'arrête avec le code 6, sans appeler B, et demande de raccourcir le compte rendu. `--context` **SHALL** être refusé avec le code 1 s'il est combiné avec `--transcript` ou `--summary`. Quand aucune de ces deux options (`--context`, `--transcript`) n'est fournie et que `CLAUDE_CODE_SESSION_ID` est absent, le message du code 5 **SHALL** citer `--context`.

- **Scenario: Hôte autre que Claude Code**
  - **Given** `CLAUDE_CODE_SESSION_ID` absent, et un fichier `contexte.md` qui contient `token=abc123secret`
  - **When** on lance `invokation ask --mode participate --context contexte.md -m "ton avis ?"`
  - **Then** le stdin de B contient la consigne `participate`, le titre « Compte rendu de la conversation, rédigé par A », le contenu du fichier avec `[REDACTED]` à la place de `abc123secret`, puis le message, et le code de sortie vaut 0
- **Scenario: Options incompatibles**
  - **When** on lance `invokation ask --mode participate --context c.md --transcript t.jsonl -m "x"`
  - **Then** le code de sortie vaut 1 et B n'est pas appelé
- **Scenario: Compte rendu trop long**
  - **Given** un `contexte.md` plus long que `--budget`
  - **When** on lance `invokation ask --mode participate --context contexte.md -m "x"`
  - **Then** le code de sortie vaut 6, B n'est pas appelé, et le message demande de raccourcir le compte rendu
- **Scenario: Hors Claude Code, sans contexte**
  - **Given** `CLAUDE_CODE_SESSION_ID` absent, et ni `--context` ni `--transcript`
  - **When** on lance `invokation ask --mode participate -m "x"`
  - **Then** le code de sortie vaut 5 et le message cite `--context`

### REQ-INVOKATION-014: Le skill dans agy (A = Antigravity)
Le skill **SHALL** pouvoir être installé dans agy en créant le lien symbolique `~/.gemini/config/skills/invokation` → `skill/`. `SKILL.md` ne **SHALL** dépendre d'aucune fonction propre à Claude Code. En particulier, le dossier du CLI est le dossier qui contient `SKILL.md`. Le `README.md` **SHALL** décrire les deux installations, Claude Code et agy.

- **Scenario: Utilisation réelle depuis agy**
  - **Given** le skill installé dans agy, avec `claude` connecté
  - **When** agy reçoit `/invokation claude` dans une conversation
  - **Then** agy (A) rédige le compte rendu, lance `ask --mode participate --backend claude --context …`, cite la réponse de B, lui répond avec `--continue` tant que le dialogue n'est pas fini, puis écrit sa synthèse
