import unittest

import support  # noqa: F401  (puts skill/ on sys.path)

from invokation.redact import redact


class RedactTest(unittest.TestCase):
    # REQ-INVOKATION-003
    def test_known_secret_shapes(self):
        samples = [
            "sk-abc123def456ghi789jkl",
            "sk-ant-api03-AbCdEf0123456789_xyz",
            "ghp_0123456789abcdefghijABCDEFGHIJ012345",
            "github_pat_11ABCDEFG0123456789_abcdefghijklmnop",
            "AKIAIOSFODNN7EXAMPLE",
            "AIzaSyA-1234567890abcdefghijklmnopqrstu",
            "xoxb-1234-5678-abcdefghij",
            "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0In0.dGVzdHNpZ25hdHVyZQ",
        ]
        for secret in samples:
            with self.subTest(secret=secret):
                text, count = redact(f"avant {secret} après")
                self.assertNotIn(secret, text)
                self.assertIn("[REDACTED]", text)
                self.assertEqual(count, 1)

    def test_private_key_block(self):
        block = "-----BEGIN RSA PRIVATE KEY-----\nMIIEow\nabc\n-----END RSA PRIVATE KEY-----"
        text, count = redact(f"clé:\n{block}\nfin")
        self.assertNotIn("MIIEow", text)
        self.assertEqual(count, 1)
        self.assertTrue(text.endswith("fin"))

    def test_assignments_keep_the_key_name(self):
        text, count = redact('password = "hunter2"\nAPI_KEY: abc123\ntoken=zzz')
        self.assertNotIn("hunter2", text)
        self.assertNotIn("abc123", text)
        self.assertNotIn("zzz", text)
        self.assertIn("password", text)
        self.assertIn("API_KEY", text)
        self.assertEqual(count, 3)

    def test_plain_text_untouched(self):
        text, count = redact("La capitale de l'Australie est Canberra.")
        self.assertEqual(text, "La capitale de l'Australie est Canberra.")
        self.assertEqual(count, 0)


if __name__ == "__main__":
    unittest.main()
