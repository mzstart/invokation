# Proposal: Skill `/invokation` — faire intervenir une IA B dans la session

- **Slug**: `invokation`
- **Playbook**: `feature`
- **Status**: Draft

## Why / Problem Statement
Pendant une session avec Claude Code (IA A), l'utilisateur veut un second avis sans quitter la conversation : qu'une autre IA (IA B) participe à la discussion, débatte avec A, tranche une question ou vérifie une réponse de A. Aujourd'hui, il faut copier-coller le contexte dans un autre outil. Le skill envoie à B le contexte réel de la session, c'est-à-dire sa transcription, puis A restitue la réponse de B et en fait la synthèse.

## Scope (In)
- 4 modes : `participate` (participer), `debate` (débattre), `arbitrate` (trancher), `verify` (vérifier).
- Contexte envoyé à B : la transcription de la session Claude Code en cours. Les messages de l'utilisateur et de A sont envoyés en entier ; les appels d'outils et leurs résultats sont tronqués à 2 000 caractères ; le raisonnement de A est exclu.
- Transcription trop longue (budget par défaut : 150 000 caractères) : A écrit un résumé du début, et on envoie ce résumé, le premier message, puis la fin de la session.
- Backends extensibles : `gemini` et `claude` sont fournis, et l'utilisateur peut en ajouter d'autres via un fichier JSON. Le prompt est envoyé sur stdin.
- Options : `--model` pour choisir le modèle, et `--read` pour que B puisse lire le dossier courant sans rien modifier.
- Masquage des secrets avant tout envoi.
- Sauvegarde de chaque échange en markdown, qui sert aussi à enchaîner les tours du dialogue.
- Dialogue en plusieurs tours, dans tous les modes : A (l'IA du chat) et B se répondent dans le chat jusqu'à un accord (`[FIN]`) ou jusqu'au plafond (5 réponses de B par défaut, `--max-turns`), puis A fait la synthèse. L'utilisateur regarde et peut couper.
- `SKILL.md` : la procédure de A pour chaque mode, avec la réponse de B citée puis la synthèse de A.
- Raccourci `/invokation <backend> [mode]`, avec `participate` par défaut. B peut être le même modèle que A.
- IA hôte autre que Claude Code (agy) : le skill s'installe aussi dans agy. A y rédige un compte rendu de la conversation, transmis avec `--context FILE`.

## Out of Scope (Non-Goals)
- Backends HTTP ou API directe, sans commande en ligne (on les ajoutera plus tard avec un adaptateur Python).
- Accès de B en écriture ou exécution de commandes par B.
- Dialogue sans plafond.
- Dialogue mené par une copie de A lancée par le CLI : c'est l'IA du chat qui répond à B.
- Validation par l'utilisateur avant chaque envoi : lancer l'invocation vaut accord.
- Lire les conversations enregistrées par agy (SQLite et protobuf non documentés, sans commande d'export) : A rédige le contexte à la place.

## Decisions
| # | Question | Decision | Source |
| :- | :--- | :--- | :--- |
| D1 | Quelle IA B ? | Extensible : `gemini` et `claude` fournis, plus des backends configurables | user |
| D2 | Contexte donné à B | Transcription complète de la session en cours | user |
| D3 | Format du débat | ~~2 tours de B, puis synthèse de A~~ remplacé par D11 à D14 | user (recommandé) |
| D4 | Périmètre v1 | Masquage des secrets, choix du modèle, sauvegarde des échanges (sans validation avant envoi) | user |
| D5 | Contenu de la transcription | Messages en entier, outils tronqués à environ 2 000 caractères, sans le raisonnement | user (recommandé) |
| D6 | Transcription trop longue | Résumé du début par A, puis la fin de la session | user |
| D7 | Ajout d'une IA B | Fichier de config JSON (commande, arguments, option de modèle, prompt sur stdin) | user (recommandé) |
| D8 | Lecture des fichiers par B | Option `--read` (lecture seule du dossier courant) ; par défaut, transcription seule | user |
| D9 | Contexte quand A n'est pas Claude Code | A rédige lui-même un compte rendu, transmis avec `--context FILE` | user (recommandé) |
| D10 | `/invokation <backend>` sans mode | `participate` | user (recommandé) |
| D11 | Qui tient le rôle de A dans le dialogue ? | L'IA du chat elle-même, qui répond à B tour après tour dans le chat | user (recommandé) |
| D12 | Arrêt du dialogue | Accord (`[FIN]` de B, ou A n'a plus rien de neuf) ou plafond (5 réponses de B, `--max-turns`) | user (recommandé) |
| D13 | Modes concernés | Tous les modes | user |
| D14 | Rôle de l'utilisateur | Spectateur : pas de pause entre les tours, Échap pour couper | user (recommandé) |

### Assumptions (defaults applied — confirm at Gate 1)
- Forme : `SKILL.md` et un CLI Python 3.12 sans dépendance (`skill/invokation/`), testé avec de fausses commandes `gemini`/`claude`, comme `apphone`.
- Déclenchement : `/invokation <mode> [question]` ou une demande en langage naturel (« demande l'avis de Gemini »…).
- Backend par défaut : `gemini`, puis `agy` (modifiable avec `INVOKATION_BACKEND`), à la demande de l'utilisateur au Gate 2.
- Sans `--read`, B tourne dans un dossier temporaire vide et sans outils de lecture ; avec `--read`, il tourne dans le dossier courant avec des outils en lecture seule.
- Le verdict de `trancher` est un avis : c'est l'utilisateur qui décide.
- Échanges sauvegardés dans `$XDG_DATA_HOME/invokation/` (par défaut `~/.local/share/invokation/`) ; backends utilisateur dans `$XDG_CONFIG_HOME/invokation/backends.json`.
- Délai par défaut de 300 s par appel à B, réglable avec `--timeout`.
- Si B échoue, A le dit et n'invente jamais la réponse de B.

## Risks & Rollback Strategy
- **Format de transcription interne** : le format `jsonl` de Claude Code n'est pas un contrat public et peut changer. Le parseur ignore les entrées qu'il ne reconnaît pas, et des tests sur fixtures signalent toute régression.
- **Données envoyées à un tiers** : la transcription part chez le fournisseur de B. Le masquage des secrets est fait au mieux, par expressions régulières, et ne garantit pas que tout soit masqué.
- **Appel de `claude` depuis `claude`** : un processus `claude -p` lancé depuis une session pourrait être bloqué ou hériter de variables d'environnement. Un test réel est prévu dans `SLICE-05`, et l'environnement passé à B sera ajusté si besoin.
- **Compte rendu de A** (`--context`) : ce n'est pas le verbatim, et A peut omettre ou biaiser des éléments. B est prévenu par le titre du contexte.
- **agy comme hôte** : le chargement des skills par agy et son bac à sable (est-ce qu'il peut lancer `claude` ?) restent à vérifier en réel (`SLICE-08`).
- **Coût et durée du dialogue** : chaque tour renvoie le contexte entier à B, et un dialogue peut durer jusqu'à 5 appels de 300 s. Le plafond et `[FIN]` bornent ce coût.
- **B n'écrit jamais `[FIN]`** : le plafond arrête le dialogue, et A peut conclure plus tôt.
- **Retour arrière** : supprimer les liens symboliques `~/.claude/skills/invokation` et `~/.gemini/config/skills/invokation`.

## Reclassification History
- None.

## Scope Changes
- 2026-12-16, à la Gate 2 : l'utilisateur veut invoquer B depuis agy aussi, et taper `/invokation agy` sans mode. Retour en spec, ajout de REQ-013, REQ-014, D9 et D10, et extension de REQ-012.
- 2026-12-16, à la Gate 2 : l'utilisateur a testé le skill. Il veut que A et B se répondent directement dans le chat, sans relance manuelle. Retour en spec : REQ-011 devient un dialogue en plusieurs tours dans tous les modes, REQ-012 et REQ-014 décrivent la boucle menée par A. Ajout de D11 à D14, qui remplacent D3.
