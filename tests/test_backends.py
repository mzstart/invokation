import unittest

from support import CliTestCase

from invokation import backends
from invokation.errors import EXIT_OK, EXIT_USAGE, InvokationError


class LoadTest(CliTestCase):
    def test_builtins_include_gemini_and_claude(self):
        loaded = backends.load()
        self.assertEqual(loaded["gemini"].command[0], "gemini")
        self.assertEqual(loaded["claude"].command[0], "claude")

    def test_agy_builtin_reads_ndjson_in_plan_mode_and_sandbox(self):
        agy = backends.load()["agy"]
        self.assertEqual(agy.protocol, "agy-stream-json")
        for read in (False, True):
            argv = agy.argv("gemini-4-neon-low", read)
            self.assertEqual(argv[0], "agy")
            self.assertIn("--sandbox", argv)
            self.assertEqual(argv[argv.index("--mode") + 1], "plan")
            self.assertEqual(argv[argv.index("--input-format") + 1], "stream-json")
            self.assertEqual(argv[argv.index("--model") + 1], "gemini-4-neon-low")

    def test_protocol_defaults_to_text(self):
        self.write_user_backends({"mistral": {"command": ["mistral-cli", "run"]}})
        self.assertEqual(backends.load()["mistral"].protocol, "text")

    def test_unknown_protocol_is_a_usage_error(self):
        self.write_user_backends({"x": {"command": ["x"], "protocol": "pigeon"}})
        with self.assertRaises(InvokationError) as caught:
            backends.load()
        self.assertEqual(caught.exception.code, EXIT_USAGE)
        self.assertIn("protocol", caught.exception.message)

    def test_user_file_adds_and_replaces_entries(self):
        self.write_user_backends(
            {
                "mistral": {"command": ["mistral-cli", "run"]},
                "gemini": {"command": ["gemini", "--autre"]},
            }
        )
        loaded = backends.load()
        self.assertEqual(loaded["mistral"].command, ["mistral-cli", "run"])
        self.assertEqual(loaded["gemini"].command, ["gemini", "--autre"])
        self.assertEqual(loaded["gemini"].model_args, [])
        self.assertIn("claude", loaded)

    def test_invalid_user_entry_is_a_usage_error(self):
        self.write_user_backends({"cassé": {"model_args": ["-m", "{model}"]}})
        with self.assertRaises(InvokationError) as caught:
            backends.load()
        self.assertEqual(caught.exception.code, EXIT_USAGE)
        self.assertIn("cassé", caught.exception.message)

    def test_unreadable_user_file_is_a_usage_error(self):
        path = self.tmp / "config" / "invokation" / "backends.json"
        path.parent.mkdir(parents=True)
        path.write_text("{pas du json", encoding="utf-8")
        with self.assertRaises(InvokationError) as caught:
            backends.load()
        self.assertEqual(caught.exception.code, EXIT_USAGE)


class ArgvTest(unittest.TestCase):
    def backend(self, **fields):
        base = {
            "name": "x",
            "command": ["x", "-p"],
            "model_args": ["--model", "{model}"],
            "read_args": ["--read-only"],
            "noread_args": ["--no-tools"],
            "default_model": None,
        }
        return backends.Backend(**(base | fields))

    def test_explicit_model(self):
        argv = self.backend().argv("sonnet", read=False)
        self.assertEqual(argv, ["x", "-p", "--model", "sonnet", "--no-tools"])

    def test_default_model_when_none_given(self):
        argv = self.backend(default_model="haiku").argv(None, read=False)
        self.assertEqual(argv, ["x", "-p", "--model", "haiku", "--no-tools"])

    def test_no_model_args_without_any_model(self):
        self.assertEqual(self.backend().argv(None, read=False), ["x", "-p", "--no-tools"])

    def test_read_uses_read_args(self):
        self.assertEqual(self.backend().argv(None, read=True), ["x", "-p", "--read-only"])

    def test_read_without_read_args_is_refused(self):
        with self.assertRaises(InvokationError) as caught:
            self.backend(read_args=None).argv(None, read=True)
        self.assertEqual(caught.exception.code, EXIT_USAGE)


class BackendsCommandTest(CliTestCase):
    def test_lists_availability(self):
        self.write_user_backends({"fantome": {"command": ["commande-introuvable-xyz"]}})
        code, out, _ = self.run_cli("backends")
        self.assertEqual(code, EXIT_OK)
        lines = {line.split()[0]: line for line in out.splitlines()}
        self.assertIn(" ok", lines["gemini"])
        self.assertIn(" ok", lines["claude"])
        self.assertIn("absent", lines["fantome"])


if __name__ == "__main__":
    unittest.main()
