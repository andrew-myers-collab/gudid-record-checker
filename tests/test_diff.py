import unittest

from gudcheck.diff import diff_rows, NEW_DI_MESSAGE
from gudcheck.samples import _clean


def row(n, di):
    return _clean(n, di, "GS1", "DEMO Probe")


class DiffTests(unittest.TestCase):
    def test_dif001_plain_change(self):
        old, new = [row(1, "09520000000011")], [row(1, "09520000000011")]
        new[0]["catalog_number"] = "DM-100-X"
        findings, _, _ = diff_rows(old, new)
        self.assertEqual([(f.id, f.severity, f.field) for f in findings], [("DIF001", "INFO", "catalog_number")])

    def test_dif002_new_di_field(self):
        old, new = [row(1, "09520000000011")], [row(1, "09520000000011")]
        new[0]["brand_name"] = "DEMO Probe Plus"
        findings, _, _ = diff_rows(old, new)
        self.assertEqual([(f.id, f.severity, f.field) for f in findings], [("DIF002", "WARN", "brand_name")])
        self.assertIn(NEW_DI_MESSAGE, findings[0].message)

    def test_added_and_removed(self):
        old = [row(1, "09520000000011"), row(2, "09520000000028")]
        new = [row(1, "09520000000011"), row(3, "09520000000035")]
        findings, added, removed = diff_rows(old, new)
        self.assertEqual(findings, [])
        self.assertEqual(added, ["09520000000035"])
        self.assertEqual(removed, ["09520000000028"])


if __name__ == "__main__":
    unittest.main()
