"""Unit tests for Aruba MCP IMAP encoding, sanitization, and safety helpers."""

import unittest

from aruba_common import mailbox_arg, quote, utf7_decode, utf7_encode
from server import _check_uids, _html_to_text, _imap_date, _meta_flags, _meta_uid


class TestArubaMcpHelpers(unittest.TestCase):
    def test_modified_utf7_roundtrip(self) -> None:
        cases = [
            "INBOX",
            "Posta inviata",
            "Caffè & Fatture",
            "Archivio/2026 — Clienti",
            "Bozze & Preventivi €",
        ]
        for folder_name in cases:
            with self.subTest(folder=folder_name):
                encoded = utf7_encode(folder_name)
                self.assertTrue(all(0x20 <= ord(ch) <= 0x7E for ch in encoded))
                self.assertEqual(utf7_decode(encoded), folder_name)

    def test_ampersand_escape_in_utf7(self) -> None:
        self.assertEqual(utf7_encode("A&B"), "A&-B")
        self.assertEqual(utf7_decode("A&-B"), "A&B")

    def test_mailbox_arg_quotes_and_escapes(self) -> None:
        self.assertEqual(quote('Folder "A" \\ B'), '"Folder \\"A\\" \\\\ B"')
        arg = mailbox_arg("Caffè")
        self.assertTrue(arg.startswith('"') and arg.endswith('"'))

    def test_check_uids_accepts_valid_lists_and_rejects_injection(self) -> None:
        self.assertEqual(_check_uids("1234"), "1234")
        self.assertEqual(_check_uids("10, 20, 305"), "10,20,305")
        for bad in ("1:*", "1234 BAD COMMAND", ""):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    _check_uids(bad)

    def test_imap_date_formatting(self) -> None:
        self.assertEqual(_imap_date("2026-12-30"), "30-Dec-2026")
        self.assertEqual(_imap_date("2026-01-05"), "05-Jan-2026")

    def test_html_to_text_strips_scripts_styles_and_unescapes(self) -> None:
        raw = (
            "<html><head><title>Ignored</title><style>body{color:red}</style></head>"
            "<body><script>alert('xss')</script><p>Ciao &amp; benvenuto!<br>Seconda riga</p></body></html>"
        )
        cleaned = _html_to_text(raw)
        self.assertNotIn("alert", cleaned)
        self.assertNotIn("color:red", cleaned)
        self.assertIn("Ciao & benvenuto!", cleaned)
        self.assertIn("Seconda riga", cleaned)

    def test_meta_parsers(self) -> None:
        meta = rb'12 (UID 9876 FLAGS (\Seen \Flagged) BODY[] {120}'
        self.assertEqual(_meta_uid(meta), "9876")
        self.assertEqual(_meta_flags(meta), [r"\Seen", r"\Flagged"])


if __name__ == "__main__":
    unittest.main()
