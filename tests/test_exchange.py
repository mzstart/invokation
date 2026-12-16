import re
import unittest
from pathlib import Path

from support import CliTestCase

from invokation import exchange
from invokation.errors import EXIT_USAGE, InvokationError


class ExchangeFileTest(CliTestCase):
    # REQ-INVOKATION-010
    def new(self, **overrides):
        fields = {"mode": "debate", "backend": "gemini", "model": None, "session": "sess-1"}
        return exchange.create(**(fields | overrides))

    def test_new_file_is_named_after_time_mode_and_backend(self):
        path = self.new().path
        self.assertEqual(path.parent, self.tmp / "data" / "invokation")
        self.assertRegex(path.name, r"^\d{8}-\d{6}-debate-gemini\.md$")

    def test_two_exchanges_in_the_same_second_get_distinct_files(self):
        first = self.new().add("A", "a").add("B", "b").save()
        second = self.new().add("A", "a").add("B", "b").save()
        self.assertNotEqual(first.path, second.path)
        self.assertTrue(first.path.exists() and second.path.exists())

    def test_round_trip(self):
        saved = self.new(model="sonnet").add("A", "thèse").add("B", "réponse").save()
        loaded = exchange.load(saved.path)
        self.assertEqual(
            (loaded.mode, loaded.backend, loaded.model), ("debate", "gemini", "sonnet")
        )
        self.assertEqual(loaded.session, "sess-1")
        self.assertEqual(
            [(t.speaker, t.text) for t in loaded.turns], [("A", "thèse"), ("B", "réponse")]
        )
        self.assertEqual(len(loaded.b_turns), 1)

    def test_file_is_readable_markdown(self):
        saved = self.new().add("A", "thèse").add("B", "réponse").save()
        text = saved.path.read_text(encoding="utf-8")
        self.assertTrue(text.startswith("<!-- invokation mode=debate backend=gemini model=- "))
        self.assertIn("## A — tour 1", text)
        self.assertIn("## B — tour 1", text)

    def test_markdown_headings_inside_a_turn_do_not_break_parsing(self):
        reply = "## B — tour 1\nun titre recopié\n\n## A — tour 2"
        saved = self.new().add("A", "x").add("B", reply).save()
        self.assertEqual(exchange.load(saved.path).turns[1].text, reply)

    def test_turn_numbers_follow_b_turns(self):
        saved = self.new().add("A", "1").add("B", "1").add("A", "2").add("B", "2").save()
        text = saved.path.read_text(encoding="utf-8")
        self.assertIn("## A — tour 2", text)
        self.assertIn("## B — tour 2", text)

    def test_not_an_exchange_file_is_a_usage_error(self):
        other = self.tmp / "autre.md"
        other.write_text("# Notes\n", encoding="utf-8")
        for path in (other, self.tmp / "absent.md"):
            with self.assertRaises(InvokationError) as caught:
                exchange.load(path)
            self.assertEqual(caught.exception.code, EXIT_USAGE)


class HistoryTest(unittest.TestCase):
    def test_history_lists_turns_in_order(self):
        ex = exchange.Exchange(Path("x.md"), "debate", "gemini", None, "s", "t")
        history = ex.add("A", "THÈSE").add("B", "OBJECTION").history()
        self.assertLess(history.index("THÈSE"), history.index("OBJECTION"))
        self.assertTrue(re.search(r"A — tour 1", history))


if __name__ == "__main__":
    unittest.main()
