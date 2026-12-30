from contextlib import redirect_stderr
from io import StringIO
import unittest

from audit_privacy import audit, findings


class PrivacyTests(unittest.TestCase):
    def test_private_data_is_detected_without_echoing_it(self):
        host = "myhost." + "tail123456." + "ts.net"
        home = "/Users" + "/someone"
        email = "user@" + "private.invalid"
        text = "\n".join([host, home, email, "Company"])
        errors = StringIO()
        with redirect_stderr(errors):
            self.assertFalse(audit([("test.json", text.encode())], ["company"]))
        self.assertEqual(len(errors.getvalue().splitlines()), 4)
        for value in text.splitlines():
            self.assertNotIn(value, errors.getvalue())

    def test_chezmoi_blocks_a_fake_credential_without_printing_it(self):
        simulated = "ghp_" + "Ag82bc9Kp" * 4
        errors = StringIO()
        with redirect_stderr(errors):
            self.assertFalse(audit([("test.json", ('api_key = "' + simulated + '"').encode())], []))
        self.assertIn("test.json", errors.getvalue())
        self.assertNotIn(simulated, errors.getvalue())

    def test_public_examples(self):
        self.assertEqual(list(findings("test@example.invalid ~/wt https://rex.example.com", [])), [])


if __name__ == "__main__":
    unittest.main()
