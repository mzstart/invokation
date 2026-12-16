import os
import unittest

from support import FIXTURES, CliTestCase

from invokation import transcript
from invokation.errors import EXIT_NO_TRANSCRIPT, EXIT_OK, EXIT_TOO_LONG, InvokationError


class LocateTest(CliTestCase):
    # REQ-INVOKATION-001 / Session courante
    def test_finds_current_session_transcript(self):
        path = self.install_transcript()
        self.assertEqual(transcript.locate(None), path)

    def test_override_path_wins(self):
        self.assertEqual(transcript.locate(str(FIXTURES / "basic.jsonl")), FIXTURES / "basic.jsonl")

    # REQ-INVOKATION-001 / Transcription introuvable
    def test_missing_transcript_exits_5(self):
        code, out, err = self.run_cli("transcript")
        self.assertEqual(code, EXIT_NO_TRANSCRIPT)
        self.assertIn("sess-1.jsonl", err)
        self.assertEqual(out, "")

    def test_missing_session_id_exits_5(self):
        del os.environ["CLAUDE_CODE_SESSION_ID"]
        code, _, err = self.run_cli("transcript")
        self.assertEqual(code, EXIT_NO_TRANSCRIPT)
        self.assertIn("CLAUDE_CODE_SESSION_ID", err)


class RenderTest(unittest.TestCase):
    # REQ-INVOKATION-002 / Filtrage
    def setUp(self):
        self.text = transcript.render(FIXTURES / "basic.jsonl")

    def test_keeps_user_and_assistant_text(self):
        self.assertIn("Quelle est la capitale de l'Australie ?", self.text)
        self.assertIn("La capitale de l'Australie est Sydney.", self.text)

    def test_drops_thinking_meta_sidechain_and_reminders(self):
        for hidden in ("RAISONNEMENT SECRET", "CONTENU DU SKILL META", "TEXTE DE SOUS-AGENT"):
            self.assertNotIn(hidden, self.text)
        self.assertNotIn("bruit interne", self.text)
        self.assertNotIn("system-reminder", self.text)

    def test_tool_call_and_truncated_result(self):
        self.assertIn("cat notes.txt", self.text)
        self.assertIn("[résultat Bash]", self.text)
        self.assertNotIn("x" * 2001, self.text)
        self.assertIn("x" * 1900, self.text)
        self.assertIn("tronqué", self.text)

    def test_order_is_preserved(self):
        self.assertLess(self.text.index("Australie ?"), self.text.index("cat notes.txt"))
        self.assertLess(self.text.index("cat notes.txt"), self.text.index("Sydney"))


def long_sections(count=100, size=2000):
    """Alternating user / A sections, each tagged MESSAGE-<n> and padded to `size`."""
    roles = ("user", "assistant")
    return [
        transcript.Section(roles[n % 2], f"MESSAGE-{n:03d} " + "z" * size) for n in range(count)
    ]


class FitTest(unittest.TestCase):
    # REQ-INVOKATION-004
    def test_short_transcript_is_sent_whole(self):
        sections = long_sections(count=3, size=10)
        fitted = transcript.fit(sections, 150_000, summary="RÉSUMÉ")
        self.assertEqual(fitted, transcript.join(sections))

    def test_too_long_without_summary_exits_6(self):
        sections = long_sections()
        with self.assertRaises(InvokationError) as caught:
            transcript.fit(sections, 150_000, summary=None)
        self.assertEqual(caught.exception.code, EXIT_TOO_LONG)
        omitted = len(transcript.join(sections)) - 150_000
        self.assertIn(f" {omitted} ", caught.exception.message)
        self.assertIn("--summary", caught.exception.message)

    def test_summary_first_message_then_longest_tail(self):
        sections = long_sections()
        fitted = transcript.fit(sections, 150_000, summary="RÉSUMÉ DE A")
        self.assertLessEqual(len(fitted), 150_000)
        positions = [
            fitted.index("RÉSUMÉ DE A"),
            fitted.index("MESSAGE-000"),
            fitted.index("MESSAGE-099"),
        ]
        self.assertEqual(positions, sorted(positions))
        self.assertNotIn("MESSAGE-001 ", fitted)
        self.assertGreater(len(fitted), 149_000)
        self.assertTrue(fitted.rstrip().endswith(transcript.join(sections).rstrip()[-1000:]))

    def test_first_message_is_the_first_user_section(self):
        sections = [transcript.Section("assistant", "AVANT")] + long_sections()
        fitted = transcript.fit(sections, 150_000, summary="R")
        self.assertIn("MESSAGE-000", fitted)

    def test_summary_too_long_for_budget_exits_6(self):
        with self.assertRaises(InvokationError) as caught:
            transcript.fit(long_sections(), 5000, summary="r" * 6000)
        self.assertEqual(caught.exception.code, EXIT_TOO_LONG)


class TranscriptCommandTest(CliTestCase):
    def test_prints_rendered_and_redacted_transcript(self):
        self.install_transcript()
        code, out, err = self.run_cli("transcript")
        self.assertEqual(code, EXIT_OK)
        self.assertIn("Sydney", out)
        self.assertIn("[REDACTED]", out)
        self.assertNotIn("sk-abc123", out)
        self.assertIn("1 secret", err)


class AccountTest(unittest.TestCase):
    # REQ-INVOKATION-013
    def test_account_gets_its_heading(self):
        text = transcript.account("Le fil de la conversation.", 1000)
        self.assertTrue(text.startswith("### Compte rendu de la conversation, rédigé par A"))
        self.assertIn("Le fil de la conversation.", text)

    def test_account_over_budget_exits_6(self):
        with self.assertRaises(InvokationError) as caught:
            transcript.account("y" * 500, 100)
        self.assertEqual(caught.exception.code, EXIT_TOO_LONG)
        self.assertIn("compte rendu", caught.exception.message)


if __name__ == "__main__":
    unittest.main()
