---
name: invokation
description: Calls a second AI (AI B, such as agy, Gemini or another Claude, possibly the same model) into the current chat to join the discussion, debate a point, settle a question, or check an answer, then talks with it turn by turn in the chat until they agree or reach a turn cap. Works from Claude Code, agy or another AI host. B receives the session transcript, or an account written by the host AI, with secrets masked. Use when the user types /invokation or /invokation <backend> (for example /invokation agy, /invokation claude), or asks, in any language, for another AI's opinion, check, debate or ruling: "ask Gemini what it thinks", "get a second opinion from another AI", "have another model check this", "debate this with Claude", "let Gemini settle it".
---

# invokation: bring an AI B into the conversation

You are AI A: Claude Code, Antigravity (agy) or another AI that loaded this skill. A
dependency-free Python CLI sends the conversation so far to AI B through B's own command-line
tool, then prints B's reply. You then answer B and keep the dialogue going yourself, in the chat,
while the user watches (section 5). B may be the same model as you (for example `claude` from
Claude Code, or `agy` from agy).

The CLI is the `invokation` folder next to this `SKILL.md` (the skill's base directory). Below,
`INVOKATION` stands for:

```bash
python3 <folder containing this SKILL.md>/invokation
```

If your tool does not show that folder, it is the target of one of these links:
`~/.claude/skills/invokation` (or `$CLAUDE_CONFIG_DIR/skills/invokation`),
`~/.gemini/config/skills/invokation`.

## 1. Read the request: backend, mode, question

The short form is `/invokation <backend> [mode] [question]`:

- A first word that is a backend name (`agy`, `claude`, `gemini`, or one listed by
  `INVOKATION backends`) picks the backend.
- The next word, if it is a mode (`participate`, `debate`, `arbitrate`, `verify`, or their French
  equivalents `participer`, `débattre`, `trancher`, `vérifier`), picks the mode. **Without a mode, use
  `participate`** and do not ask.
- The rest is the question for B. Without one, ask B for its view on the current topic.

Examples: `/invokation agy` → `--backend agy --mode participate`;
`/invokation claude verify` → `--backend claude --mode verify`.

Requests in plain words work too, in any language ("have Gemini check your answer"):

| The user wants B to… | `--mode` |
| :--- | :--- |
| join in, give its own view | `participate` |
| argue against a position | `debate` |
| decide between options or answers | `arbitrate` |
| check an answer (yours by default) | `verify` |

- Backend: always pass `--backend`.
  - `agy` (the CLI's default): Antigravity CLI, Google's successor to Gemini CLI. Use it when
    the user asks for Gemini. Its models are listed by `agy models` (for example `gemini-4-neon-low`).
  - `gemini`: Gemini CLI. Google no longer accepts its personal sign-in; it
    works only with an API key. If it fails with code 3, offer `agy`.
  - `claude`: another Claude, for example `--backend claude --model haiku`.

  `INVOKATION backends` lists the configured backends and whether their command is installed.
  Users add their own in `~/.config/invokation/backends.json`.
- Model: pass `--model` only if the user names one (for example `--backend claude --model haiku`).
- Files: B runs in an empty folder and sees only the conversation. Add `--read` only when the user
  asks B to look at the project; B then gets read-only access to the current folder. B never gets
  write access.
- Turns: B answers at most 5 times in one dialogue. If the user gives another number ("in 3
  turns", "at most 2 rounds"), pass it as `--max-turns N` on **every** call of the dialogue.
- If the request names no backend and no mode can be inferred, ask the user in one short question
  rather than guessing. If it gives a mode or a question but no backend, use `agy`.

## 2. Pick where the conversation comes from

- **In Claude Code** (the `CLAUDE_CODE_SESSION_ID` environment variable is set): nothing to do.
  The CLI reads the session transcript itself.
- **Anywhere else** (agy or another AI): the CLI cannot read your conversation, so you write it.
  In a file, write a faithful account of the conversation so far, in its language: the user's
  goal and each of their requests (quote the important ones word for word), your answers and the
  facts or code they rely on, the decisions taken, and the open questions. Keep it under the
  `--budget` (150 000 characters). Then add `--context /path/to/context.md` to the command. B is
  told it is your account, not the verbatim conversation.

## 3. Write your message to B

Write what you want from B in a temporary file (the session scratchpad if there is one), in the
user's language. B already receives the conversation, so do not repeat it. Say precisely:

- `participate`: the question you want B's view on.
- `debate`: your thesis, with your main arguments.
- `arbitrate`: the question and each option, stated fairly, including the one you do not favour.
- `verify`: which answer to check. On the first call the message is optional: without one, B
  checks your last answer.

Every later message (section 5) is mandatory, whatever the mode.

## 4. Run it

```bash
INVOKATION ask --mode verify --backend claude --message-file /path/to/message.md
# outside Claude Code:
INVOKATION ask --mode participate --backend claude --context /path/to/context.md \
  --message-file /path/to/message.md
```

The command can take several minutes (default timeout 300 s, change it with `--timeout`). Run it
in the foreground with a Bash timeout above that value.

The output starts with `[invokation]` lines: backend, model, mode, the number of secrets masked
and the turn (`tour 2/5`, the CLI writes French), then the path of the saved exchange, and
`[invokation] B a mis fin au dialogue ([FIN]).` when B closed the dialogue. The rest is B's reply.

### Transcript too long (exit code 6)

The transcript is capped by `--budget` (150 000 characters by default). Past that, the CLI stops
with code 6 and tells you how many characters would be left out. Then:

1. Write a faithful summary of the start of the session in a file: the user's goal, the decisions
   taken, what was tried and what failed, and the open questions.
2. Run the same command again with `--summary /path/to/summary.md`. B receives your summary, the
   user's first message, and the end of the conversation.

With `--context`, code 6 means your account is too long: shorten it and run again.

## 5. Dialogue: talk with B in the chat

In every mode, you run the dialogue with B yourself, turn by turn, without waiting for the user.
The user is a spectator: do not ask them anything between turns. They can interrupt you at any
time.

Each turn appears in the chat, in this order (write the labels below, like everything else you
write in the chat, in the user's language):

1. **Your message to B.** Before each call, write in the chat what you are sending, under a line
   such as `**A → B (agy):**`. For the first turn, this is the message from section 3. Do not
   tell B which turn it is, and do not ask it to conclude: the CLI already tells B the turn and
   the cap, and asks it to conclude on the last turn only.
2. **The call.** The first one as in section 4. Every later one adds
   `--continue <exchange path from the header>` with a new `--message-file`. Keep the same mode,
   the same backend, the same `--context` file if you use one, and the same `--max-turns` if you
   set one. The model is reused.
3. **B's reply, verbatim.** Under a line such as `**B (agy · turn 2/5):**`, quote it in a block
   quote. Do not shorten, reword or translate it.
4. **Your answer.** Read B's reply as a peer: say where B is right and where you disagree, and why,
   or answer its questions. That answer is your next message to B (back to step 1).

Stop as soon as one of these holds:

- the output says `B a mis fin au dialogue ([FIN])`;
- you agree with B and have nothing new to add;
- the turn reached the cap (`tour 5/5`): B has concluded, and a further `--continue` is refused;
- a call fails (see Failures).

Do not prolong a dialogue that has stopped bringing anything new. Each call can take minutes.

## 6. Report to the user

Once the dialogue has stopped:

1. Write your synthesis, clearly separate from the turns above, under a heading such as
   `## Synthesis`: where you and B agree, where you still disagree and why, and what changes for
   the user (a corrected answer, a new risk, a decision).
2. For `arbitrate`, present B's `Verdict :` line as one opinion to weigh. The user decides.
3. For `verify`, if B finds a real error, say so plainly and give the corrected answer. If you
   think B is wrong, explain why.
4. Mention the number of masked secrets when it is not zero, and the path of the exchange file.

## Failures

Never write a reply in B's place, and never present a guess as B's answer.

| Exit code | Meaning | What to do |
| :---: | :--- | :--- |
| 1 | Wrong usage (unknown backend, dialogue at its cap, missing message, mismatched `--continue`…) | Read the message, fix the command. |
| 2 | B's command is not installed | Tell the user; `INVOKATION backends` shows what is available. |
| 3 | B's command failed or answered nothing | Report its error message. You may offer another backend, but do not switch without the user's agreement. |
| 4 | B did not answer in time; it was stopped | Report it; offer a longer `--timeout`. |
| 5 | No transcript found for this session | Outside Claude Code, write the account and use `--context` (section 2). Otherwise report it; `--transcript FILE` points to a `.jsonl` explicitly. |
| 6 | Transcript or account over budget | Write the summary, or shorten the account, and retry (section 4). |

`INVOKATION transcript` prints the transcript as B would receive it, secrets masked, to check it.
