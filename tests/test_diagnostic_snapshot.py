import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from diagnostic_snapshot import DiagnosticInputError, parse_os_release_snapshot


class DiagnosticSnapshotTests(unittest.TestCase):
    def test_normalizes_allowlisted_fields_without_host_access(self):
        result = parse_os_release_snapshot(
            'NAME="Debian GNU/Linux"\nID=debian\nID_LIKE="debian linux"\n'
            'VERSION_ID="13"\nVERSION_CODENAME=trixie\nPRETTY_NAME="Debian 13"\n',
            architecture="x86_64",
        )
        self.assertEqual("debian", result["distribution"]["id"])
        self.assertEqual(["debian", "linux"], result["distribution"]["id_like"])
        self.assertEqual("x86_64", result["architecture"])
        self.assertFalse(result["host_inspected"])
        self.assertFalse(result["secrets_included"])
        self.assertEqual("fixture_or_caller_supplied", result["status"])

    def test_unknown_and_sensitive_keys_are_discarded(self):
        result = parse_os_release_snapshot(
            'ID=debian\nHOME_URL=https://example.invalid\n'
            'ROOT_PASSWORD="never-return-this"\nTOKEN=secret\n'
        )
        serialized = repr(result)
        self.assertNotIn("never-return-this", serialized)
        self.assertNotIn("ROOT_PASSWORD", serialized)
        self.assertNotIn("TOKEN", serialized)
        self.assertNotIn("HOME_URL", serialized)
        self.assertEqual("debian", result["distribution"]["id"])

    def test_comments_and_blank_lines_are_accepted(self):
        result = parse_os_release_snapshot('# generated\n\nID=ubuntu\n')
        self.assertEqual("ubuntu", result["distribution"]["id"])

    def test_duplicate_keys_are_rejected(self):
        with self.assertRaisesRegex(DiagnosticInputError, "duplicate key"):
            parse_os_release_snapshot("ID=debian\nID=ubuntu\n")

    def test_malformed_quotes_are_rejected(self):
        with self.assertRaises(DiagnosticInputError):
            parse_os_release_snapshot('NAME="unterminated\n')

    def test_multiple_tokens_are_rejected(self):
        with self.assertRaises(DiagnosticInputError):
            parse_os_release_snapshot("NAME=two words\n")

    def test_shell_substitution_is_data_not_execution(self):
        result = parse_os_release_snapshot('NAME="$(touch /tmp/should-not-exist)"\n')
        self.assertEqual("$(touch /tmp/should-not-exist)", result["distribution"]["name"])

    def test_invalid_architecture_is_rejected(self):
        for architecture in ("", "../x", "x86_64;id", "a" * 65):
            with self.subTest(architecture=architecture):
                with self.assertRaises(DiagnosticInputError):
                    parse_os_release_snapshot("ID=debian\n", architecture=architecture)

    def test_nul_and_oversized_input_are_rejected(self):
        with self.assertRaisesRegex(DiagnosticInputError, "NUL"):
            parse_os_release_snapshot("ID=debian\x00")
        with self.assertRaisesRegex(DiagnosticInputError, "64 KiB"):
            parse_os_release_snapshot("X" * (64 * 1024 + 1))

    def test_control_characters_and_long_lines_are_rejected(self):
        with self.assertRaises(DiagnosticInputError):
            parse_os_release_snapshot("NAME=bad\x01value\n")
        with self.assertRaisesRegex(DiagnosticInputError, "length limit"):
            parse_os_release_snapshot("X" * 4097 + "=x\n")

    def test_id_like_values_are_validated(self):
        with self.assertRaisesRegex(DiagnosticInputError, "ID_LIKE"):
            parse_os_release_snapshot("ID_LIKE=debian;touch\n")

    def test_input_must_be_text(self):
        with self.assertRaises(DiagnosticInputError):
            parse_os_release_snapshot(b"ID=debian")


if __name__ == "__main__":
    unittest.main()
