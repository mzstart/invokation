import json
import os
import re
from pathlib import Path

from support import CliTestCase

from invokation import exchange, prompts
from invokation.errors import (
    EXIT_BACKEND_FAILED,
    EXIT_BACKEND_MISSING,
    EXIT_NO_TRANSCRIPT,
    EXIT_OK,
    EXIT_TIMEOUT,
    EXIT_TOO_LONG,
    EXIT_USAGE,
)


class AskTestCase(CliTestCase):
    def setUp(self):
        super().setUp()
        self.install_transcript()

    def only_call(self) -> dict:
        calls = self.calls()
        self.assertEqual(len(calls), 1)
        return calls[0]


class PromptTest(AskTestCase):
    def test_verify_sends_instruction_then_transcript(self):
        os.environ["FAKE_REPLY"] = "Verdict : incorrect, c'est Canberra."
        code, out, _ = self.run_cli("ask", "--mode", "verify")
        self.assertEqual(code, EXIT_OK)
        stdin = self.only_call()["stdin"]
        self.assertTrue(stdin.startswith(prompts.instruction("verify")))
        self.assertIn("Sydney", stdin)
        self.assertIn("Verdict : incorrect, c'est Canberra.", out)

    def test_order_is_instruction_context_message(self):
        code, _, _ = self.run_cli("ask", "--mode", "participate", "--message", "MA QUESTION")
        self.assertEqual(code, EXIT_OK)
        stdin = self.only_call()["stdin"]
        positions = [
            stdin.index(prompts.instruction("participate")),
            stdin.index("Sydney"),
            stdin.index("MA QUESTION"),
        ]
        self.assertEqual(positions, sorted(positions))

    def test_message_file(self):
        message = self.tmp / "message.md"
        message.write_text("QUESTION DEPUIS UN FICHIER", encoding="utf-8")
        code, _, _ = self.run_cli("ask", "--mode", "debate", "--message-file", str(message))
        self.assertEqual(code, EXIT_OK)
        self.assertIn("QUESTION DEPUIS UN FICHIER", self.only_call()["stdin"])

    def test_each_mode_has_its_own_instruction(self):
        self.assertIn("Verdict", prompts.instruction("arbitrate"))
        for verdict in ("correct", "partiellement correct", "incorrect"):
            self.assertIn(verdict, prompts.instruction("verify"))

    def test_message_is_required_except_for_verify(self):
        for mode in ("participate", "debate", "arbitrate"):
            code, _, err = self.run_cli("ask", "--mode", mode)
            self.assertEqual(code, EXIT_USAGE, mode)
            self.assertIn("message", err)
        self.assertEqual(self.calls(), [])

    def test_unknown_mode_is_a_usage_error(self):
        code, _, _ = self.run_cli("ask", "--mode", "bavarder", "--message", "Q")
        self.assertEqual(code, EXIT_USAGE)


class RedactionTest(AskTestCase):
    def test_secret_in_tool_result_is_masked(self):
        code, out, _ = self.run_cli("ask", "--mode", "verify")
        self.assertEqual(code, EXIT_OK)
        stdin = self.only_call()["stdin"]
        self.assertIn("[REDACTED]", stdin)
        self.assertNotIn("sk-abc123", stdin)
        self.assertIn("1 secret", out)

    def test_secret_in_message_is_masked(self):
        self.run_cli("ask", "--mode", "participate", "--message", "token=abcd1234efgh")
        stdin = self.only_call()["stdin"]
        self.assertNotIn("abcd1234efgh", stdin)


class BackendChoiceTest(AskTestCase):
    def test_user_backend_runs_its_command(self):
        self.write_user_backends({"mistral": {"command": ["mistral-cli", "run"]}})
        code, _, _ = self.run_cli(
            "ask", "--backend", "mistral", "--mode", "participate", "--message", "Q"
        )
        self.assertEqual(code, EXIT_OK)
        call = self.only_call()
        self.assertEqual(call["argv"], ["mistral-cli", "run"])
        self.assertIn("Q", call["stdin"])

    def test_default_backend_is_agy(self):
        del os.environ["INVOKATION_BACKEND"]
        os.environ["FAKE_REPLY"] = agy_events({"status": "SUCCESS", "response": "R"})
        code, _, _ = self.run_cli("ask", "--mode", "verify")
        self.assertEqual(code, EXIT_OK)
        self.assertEqual(self.only_call()["argv"][0], "agy")

    def test_default_backend_from_environment(self):
        os.environ["INVOKATION_BACKEND"] = "claude"
        self.run_cli("ask", "--mode", "verify")
        self.assertEqual(self.only_call()["argv"][0], "claude")

    def test_explicit_model(self):
        self.run_cli(
            "ask", "--backend", "claude", "--model", "sonnet", "--mode", "participate", "-m", "Q"
        )
        argv = self.only_call()["argv"]
        self.assertIn("--model sonnet", " ".join(argv))

    def test_unknown_backend_is_a_usage_error(self):
        code, _, err = self.run_cli("ask", "--backend", "inconnu", "--mode", "verify")
        self.assertEqual(code, EXIT_USAGE)
        self.assertIn("gemini", err)
        self.assertEqual(self.calls(), [])


class ReadAccessTest(AskTestCase):
    def test_default_runs_in_an_empty_temp_dir_then_deletes_it(self):
        self.run_cli("ask", "--mode", "verify")
        call = self.only_call()
        self.assertNotEqual(Path(call["cwd"]).resolve(), Path.cwd().resolve())
        self.assertEqual(call["cwd_listing"], [])
        self.assertFalse(Path(call["cwd"]).exists())
        self.assertNotIn("--approval-mode", call["argv"])

    def test_read_runs_in_cwd_with_read_args(self):
        project = self.tmp / "projet"
        project.mkdir()
        previous = os.getcwd()
        os.chdir(project)
        self.addCleanup(os.chdir, previous)
        code, _, _ = self.run_cli("ask", "--read", "--backend", "gemini", "--mode", "verify")
        self.assertEqual(code, EXIT_OK)
        call = self.only_call()
        self.assertEqual(Path(call["cwd"]).resolve(), project.resolve())
        self.assertIn("--approval-mode plan", " ".join(call["argv"]))

    def test_read_without_read_args_is_refused(self):
        self.write_user_backends({"mistral": {"command": ["mistral-cli", "run"]}})
        code, _, _ = self.run_cli("ask", "--read", "--backend", "mistral", "--mode", "verify")
        self.assertEqual(code, EXIT_USAGE)
        self.assertEqual(self.calls(), [])


class FailureTest(AskTestCase):
    def test_missing_command(self):
        self.write_user_backends({"fantome": {"command": ["commande-introuvable-xyz"]}})
        code, out, err = self.run_cli("ask", "--backend", "fantome", "--mode", "verify")
        self.assertEqual(code, EXIT_BACKEND_MISSING)
        self.assertIn("commande-introuvable-xyz", err)
        self.assertEqual(out, "")

    def test_nonzero_exit_shows_stderr(self):
        os.environ["FAKE_EXIT"] = "7"
        os.environ["FAKE_STDERR"] = "quota dépassé"
        code, out, err = self.run_cli("ask", "--mode", "verify")
        self.assertEqual(code, EXIT_BACKEND_FAILED)
        self.assertIn("quota dépassé", err)
        self.assertIn("7", err)
        self.assertEqual(out, "")

    def test_long_stderr_is_truncated(self):
        os.environ["FAKE_EXIT"] = "1"
        os.environ["FAKE_STDERR"] = "e" * 10000
        _, _, err = self.run_cli("ask", "--mode", "verify")
        self.assertLess(len(err), 3000)
        self.assertIn("tronqué", err)

    def test_empty_reply(self):
        os.environ["FAKE_EMPTY"] = "1"
        code, out, err = self.run_cli("ask", "--mode", "verify")
        self.assertEqual(code, EXIT_BACKEND_FAILED)
        self.assertIn("vide", err)
        self.assertEqual(out, "")

    def test_timeout_kills_the_process(self):
        os.environ["FAKE_SLEEP"] = "5"
        code, out, err = self.run_cli("ask", "--timeout", "1", "--mode", "verify")
        self.assertEqual(code, EXIT_TIMEOUT)
        self.assertIn("1 s", err)
        self.assertEqual(out, "")
        with self.assertRaises(ProcessLookupError):
            os.kill(self.only_call()["pid"], 0)

    def test_missing_transcript_does_not_call_b(self):
        os.environ["CLAUDE_CODE_SESSION_ID"] = "autre-session"
        code, _, _ = self.run_cli("ask", "--mode", "verify")
        self.assertEqual(code, EXIT_NO_TRANSCRIPT)
        self.assertEqual(self.calls(), [])


class BudgetTest(AskTestCase):
    # REQ-INVOKATION-004
    def setUp(self):
        super().setUp()
        self.long = self.tmp / "long.jsonl"
        lines = []
        for n in range(100):
            role = ("user", "assistant")[n % 2]
            text = f"MESSAGE-{n:03d} " + "z" * 2000
            lines.append(json.dumps({"type": role, "message": {"role": role, "content": text}}))
        self.long.write_text("\n".join(lines) + "\n", encoding="utf-8")
        self.base = ["ask", "--mode", "participate", "-m", "Q", "--transcript", str(self.long)]

    def test_too_long_without_summary(self):
        code, out, err = self.run_cli(*self.base, "--budget", "150000")
        self.assertEqual(code, EXIT_TOO_LONG)
        self.assertIn("--summary", err)
        self.assertEqual(out, "")
        self.assertEqual(self.calls(), [])

    def test_with_summary(self):
        summary = self.tmp / "resume.md"
        summary.write_text("RÉSUMÉ DE A, avec password=hunter22", encoding="utf-8")
        code, _, _ = self.run_cli(*self.base, "--summary", str(summary))
        self.assertEqual(code, EXIT_OK)
        stdin = self.only_call()["stdin"]
        for expected in ("RÉSUMÉ DE A", "MESSAGE-000", "MESSAGE-099"):
            self.assertIn(expected, stdin)
        self.assertNotIn("MESSAGE-001 ", stdin)
        self.assertNotIn("hunter22", stdin)

    def test_large_budget_sends_everything(self):
        code, _, _ = self.run_cli(*self.base, "--budget", "1000000")
        self.assertEqual(code, EXIT_OK)
        self.assertIn("MESSAGE-050", self.only_call()["stdin"])


def exchange_path(out: str) -> Path:
    match = re.search(r"échange : (\S+\.md)", out)
    assert match, out
    return Path(match.group(1))


class ExchangeSavingTest(AskTestCase):
    # REQ-INVOKATION-010
    def test_success_saves_the_exchange_and_prints_its_path(self):
        os.environ["FAKE_REPLY"] = "RÉPONSE DE B"
        code, out, _ = self.run_cli("ask", "--mode", "participate", "-m", "QUESTION DE A")
        self.assertEqual(code, EXIT_OK)
        saved = exchange_path(out)
        text = saved.read_text(encoding="utf-8")
        self.assertIn("QUESTION DE A", text)
        self.assertIn("RÉPONSE DE B", text)
        self.assertNotIn("Sydney", text)
        self.assertIn("session=sess-1", text)

    def test_failure_saves_nothing(self):
        os.environ["FAKE_EXIT"] = "1"
        self.run_cli("ask", "--mode", "participate", "-m", "Q")
        self.assertFalse((self.tmp / "data" / "invokation").exists())


class DialogueTest(AskTestCase):
    # REQ-INVOKATION-011
    def first_turn(self, mode: str = "participate") -> Path:
        os.environ["FAKE_REPLY"] = "PREMIER AVIS DE B, token=valeursecrete123"
        code, out, _ = self.run_cli("ask", "--mode", mode, "-m", "PREMIER MESSAGE DE A")
        self.assertEqual(code, EXIT_OK)
        os.environ["FAKE_REPLY"] = "SECOND AVIS DE B"
        return exchange_path(out)

    def test_first_turn_gets_turn_line_and_end_instruction(self):
        _, out, _ = self.run_cli("ask", "--mode", "participate", "-m", "Q")
        stdin = self.only_call()["stdin"]
        self.assertIn("Tour 1 sur 5 au plus", stdin)
        self.assertIn(prompts.instruction("dialogue"), stdin)
        self.assertNotIn(prompts.instruction("final"), stdin)
        self.assertIn("tour 1/5", out)

    def test_second_turn_in_participate(self):
        saved = self.first_turn()
        code, out, _ = self.run_cli(
            "ask", "--mode", "participate", "--continue", str(saved), "-m", "réponse de A"
        )
        self.assertEqual(code, EXIT_OK)
        stdin = self.calls()[1]["stdin"]
        positions = [
            stdin.index("Sydney"),
            stdin.index("PREMIER MESSAGE DE A"),
            stdin.index("PREMIER AVIS DE B"),
            stdin.index("réponse de A"),
        ]
        self.assertEqual(positions, sorted(positions))
        self.assertIn("Tour 2 sur 5 au plus", stdin)
        self.assertIn(prompts.instruction("dialogue"), stdin)
        self.assertIn("[FIN]", prompts.instruction("dialogue"))
        self.assertNotIn("valeursecrete123", stdin)
        self.assertIn("tour 2/5", out)
        self.assertEqual(exchange_path(out), saved)
        self.assertEqual(len(exchange.load(saved).b_turns), 2)

    def test_last_turn_concludes(self):
        saved = self.first_turn("debate")
        code, _, _ = self.run_cli(
            "ask", "--mode", "debate", "--continue", str(saved), "--max-turns", "2",
            "-m", "réplique",
        )  # fmt: skip
        self.assertEqual(code, EXIT_OK)
        stdin = self.calls()[1]["stdin"]
        self.assertIn(prompts.instruction("final"), stdin)
        self.assertNotIn(prompts.instruction("dialogue"), stdin)
        self.assertIn("Tour 2 sur 2 au plus", stdin)

    def test_single_turn_cap_concludes_at_once(self):
        self.run_cli("ask", "--mode", "arbitrate", "--max-turns", "1", "-m", "Q")
        self.assertIn(prompts.instruction("final"), self.only_call()["stdin"])

    def test_turn_beyond_cap_is_refused(self):
        saved = self.first_turn()
        self.run_cli(
            "ask", "--mode", "participate", "--continue", str(saved), "--max-turns", "2", "-m", "R1"
        )
        code, _, err = self.run_cli(
            "ask", "--mode", "participate", "--continue", str(saved), "--max-turns", "2", "-m", "R2"
        )
        self.assertEqual(code, EXIT_USAGE)
        self.assertIn("2", err)
        self.assertEqual(len(self.calls()), 2)
        self.assertEqual(len(exchange.load(saved).b_turns), 2)

    def test_b_ends_the_dialogue(self):
        os.environ["FAKE_REPLY"] = "D'accord avec A.\n\n[FIN]\n"
        code, out, _ = self.run_cli("ask", "--mode", "participate", "-m", "Q")
        self.assertEqual(code, EXIT_OK)
        self.assertIn("D'accord avec A.", out)
        self.assertNotIn("[FIN]", out.replace("([FIN])", ""))
        self.assertIn("[invokation] B a mis fin au dialogue", out)
        saved = exchange.load(exchange_path(out))
        self.assertEqual(saved.b_turns[-1].text, "D'accord avec A.")

    def test_formatted_end_marker_is_recognised(self):
        for line in ("`[FIN]`", "**[FIN]**", "  [FIN]  "):
            self.assertEqual(prompts.end_marker(f"Accord.\n{line}\n"), ("Accord.\n", True), line)

    def test_fin_inside_the_reply_is_kept(self):
        os.environ["FAKE_REPLY"] = "Le marqueur [FIN] arrive plus tard.\nSuite."
        _, out, _ = self.run_cli("ask", "--mode", "participate", "-m", "Q")
        self.assertIn("Le marqueur [FIN] arrive plus tard.", out)
        self.assertNotIn("mis fin au dialogue", out)

    def test_message_is_required_to_answer_even_in_verify(self):
        os.environ["FAKE_REPLY"] = "Verdict : correct"
        _, out, _ = self.run_cli("ask", "--mode", "verify")
        code, _, err = self.run_cli(
            "ask", "--mode", "verify", "--continue", str(exchange_path(out))
        )
        self.assertEqual(code, EXIT_USAGE)
        self.assertIn("message", err)
        self.assertEqual(len(self.calls()), 1)

    def test_invalid_cap(self):
        for value in ("0", "-1", "deux"):
            code, _, _ = self.run_cli(
                "ask", "--mode", "participate", "--max-turns", value, "-m", "Q"
            )
            self.assertEqual(code, EXIT_USAGE, value)
        self.assertEqual(self.calls(), [])

    def test_continue_requires_same_mode_and_backend(self):
        saved = self.first_turn("debate")
        for extra in (["--mode", "arbitrate"], ["--mode", "debate", "--backend", "claude"]):
            code, _, _ = self.run_cli("ask", *extra, "--continue", str(saved), "-m", "R")
            self.assertEqual(code, EXIT_USAGE, extra)
        self.assertEqual(len(self.calls()), 1)

    def test_continue_reuses_the_exchange_model(self):
        os.environ["FAKE_REPLY"] = "B1"
        _, out, _ = self.run_cli(
            "ask", "--backend", "claude", "--model", "haiku", "--mode", "debate", "-m", "T"
        )
        self.run_cli(
            "ask", "--backend", "claude", "--mode", "debate", "--continue", str(exchange_path(out)),
            "-m", "R",
        )  # fmt: skip
        self.assertIn("--model haiku", " ".join(self.calls()[1]["argv"]))

    def test_continue_with_missing_file(self):
        code, _, _ = self.run_cli(
            "ask", "--mode", "debate", "--continue", str(self.tmp / "absent.md"), "-m", "R"
        )
        self.assertEqual(code, EXIT_USAGE)
        self.assertEqual(self.calls(), [])


def agy_events(*results: dict) -> str:
    """What agy prints in stream-json: an init event, a step, then the given result events."""
    lines = [
        {"event": "init", "conversation_id": "c1", "init": {"cwd": "/tmp"}},
        {"event": "step_update", "step_update": {"step_type": "agent_response", "text_delta": "…"}},
        *({"event": "result", "result": result} for result in results),
    ]
    return "\n".join(json.dumps(line, ensure_ascii=False) for line in lines)


class AgyTest(AskTestCase):
    def ask(self):
        return self.run_cli("ask", "--mode", "verify", "--backend", "agy")

    def test_prompt_is_one_ndjson_user_message_and_reply_is_the_result(self):
        os.environ["FAKE_REPLY"] = agy_events(
            {"status": "SUCCESS", "response": "Verdict : incorrect, c'est Canberra.\n"}
        )
        code, out, _ = self.ask()
        self.assertEqual(code, EXIT_OK)
        lines = self.only_call()["stdin"].splitlines()
        self.assertEqual(len(lines), 1)
        message = json.loads(lines[0])
        self.assertEqual(message["event"], "user")
        self.assertEqual(message["message"]["role"], "user")
        self.assertTrue(message["message"]["content"].startswith(prompts.instruction("verify")))
        self.assertIn("Sydney", message["message"]["content"])
        self.assertIn("Verdict : incorrect, c'est Canberra.", out)
        self.assertNotIn('"event"', out)
        saved = next((self.tmp / "data" / "invokation").glob("*-verify-agy.md"))
        self.assertIn("c'est Canberra.", saved.read_text(encoding="utf-8"))
        self.assertNotIn('"event"', saved.read_text(encoding="utf-8"))

    def test_secret_is_masked_inside_the_ndjson(self):
        code, _, _ = self.run_cli(
            "ask", "--mode", "participate", "--backend", "agy", "-m", "token=abcd1234efgh"
        )
        self.assertNotIn("abcd1234efgh", self.only_call()["stdin"])

    def test_error_status_is_a_backend_failure(self):
        os.environ["FAKE_REPLY"] = agy_events(
            {"status": "ERROR", "response": "", "error": "quota épuisé"}
        )
        code, _, err = self.ask()
        self.assertEqual(code, EXIT_BACKEND_FAILED)
        self.assertIn("quota épuisé", err)
        self.assertFalse((self.tmp / "data" / "invokation").exists())

    def test_output_without_result_event_is_a_backend_failure(self):
        os.environ["FAKE_REPLY"] = 'pas du json\n{"event": "init"}'
        code, _, err = self.ask()
        self.assertEqual(code, EXIT_BACKEND_FAILED)
        self.assertIn("result", err)

    def test_empty_response_is_a_backend_failure(self):
        os.environ["FAKE_REPLY"] = agy_events({"status": "SUCCESS", "response": " \n"})
        code, _, err = self.ask()
        self.assertEqual(code, EXIT_BACKEND_FAILED)
        self.assertIn("vide", err)


class ContextTest(AskTestCase):
    # REQ-INVOKATION-013
    def setUp(self):
        super().setUp()
        os.environ.pop("CLAUDE_CODE_SESSION_ID")
        self.context = self.tmp / "contexte.md"
        self.context.write_text("COMPTE RENDU DE A avec token=abc123secret", encoding="utf-8")

    def test_context_replaces_the_transcript_and_is_masked(self):
        code, _, _ = self.run_cli(
            "ask", "--mode", "participate", "--context", str(self.context), "-m", "ton avis ?"
        )
        self.assertEqual(code, EXIT_OK)
        stdin = self.only_call()["stdin"]
        positions = [
            stdin.index(prompts.instruction("participate")),
            stdin.index("Compte rendu de la conversation, rédigé par A"),
            stdin.index("COMPTE RENDU DE A"),
            stdin.index("ton avis ?"),
        ]
        self.assertEqual(positions, sorted(positions))
        self.assertNotIn("abc123secret", stdin)
        self.assertNotIn("Sydney", stdin)

    def test_context_with_transcript_or_summary_is_a_usage_error(self):
        for extra in (["--transcript", "t.jsonl"], ["--summary", str(self.context)]):
            code, _, _ = self.run_cli(
                "ask", "--mode", "participate", "--context", str(self.context), "-m", "x", *extra
            )
            self.assertEqual(code, EXIT_USAGE, extra)
        self.assertEqual(self.calls(), [])

    def test_too_long_context_asks_to_shorten_it(self):
        self.context.write_text("y" * 500, encoding="utf-8")
        code, _, err = self.run_cli(
            "ask", "--mode", "participate", "--context", str(self.context), "-m", "x",
            "--budget", "100",
        )  # fmt: skip
        self.assertEqual(code, EXIT_TOO_LONG)
        self.assertIn("compte rendu", err)
        self.assertEqual(self.calls(), [])

    def test_unreadable_context_is_a_usage_error(self):
        code, _, _ = self.run_cli(
            "ask", "--mode", "participate", "--context", str(self.tmp / "absent.md"), "-m", "x"
        )
        self.assertEqual(code, EXIT_USAGE)

    def test_outside_claude_code_without_context_points_to_it(self):
        code, _, err = self.run_cli("ask", "--mode", "participate", "-m", "x")
        self.assertEqual(code, EXIT_NO_TRANSCRIPT)
        self.assertIn("--context", err)
        self.assertEqual(self.calls(), [])
