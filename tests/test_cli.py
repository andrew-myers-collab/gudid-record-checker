import contextlib
import io
import json
import os
import shutil
import tempfile
import unittest

from gudcheck.cli import main
from gudcheck.csvio import read_text
from tests.test_samples import EXPECTED_DEVICES, EXPECTED_PACKAGES, SAMPLES
from gudcheck import samples

DEVICES = os.path.join(SAMPLES, "devices.csv")
PACKAGES = os.path.join(SAMPLES, "packages.csv")


def run(*argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = main(list(argv))
        except SystemExit as exc:  # argparse usage errors
            code = exc.code
    return code, out.getvalue(), err.getvalue()


class CliTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def write(self, name, text, newline="\n"):
        path = os.path.join(self.tmp, name)
        with open(path, "w", encoding="utf-8", newline="") as fh:
            fh.write(text.replace("\n", newline))
        return path

    def test_exit_codes(self):
        lines = read_text(DEVICES).splitlines()
        clean = self.write("clean.csv", "\n".join(lines[:4]) + "\n")
        self.assertEqual(run("check", clean, "--today", "2026-12-01")[0], 0)
        self.assertEqual(run("check", DEVICES, "--today", "2026-12-01")[0], 1)
        self.assertEqual(run("check", os.path.join(self.tmp, "missing.csv"))[0], 2)
        bad = self.write("bad.csv", lines[0] + ",extra_column\n")
        code, _, err = run("check", bad)
        self.assertEqual(code, 2)
        self.assertIn("unknown header column", err)
        self.assertEqual(run("check", DEVICES, "--today", "2026-13-01")[0], 2)
        self.assertEqual(run("nosuchcommand")[0], 2)

    def test_json_shape(self):
        code, out, _ = run("check", DEVICES, "--packages", PACKAGES, "--format", "json", "--today", "2026-12-01")
        doc = json.loads(out)
        self.assertEqual(code, 1)
        self.assertEqual(set(doc), {"records", "findings", "summary"})
        self.assertEqual(doc["records"], 14)
        self.assertEqual(set(doc["findings"][0]), {"di", "id", "severity", "field", "message"})
        self.assertEqual(set(doc["summary"]), {"ERROR", "WARN"})
        self.assertEqual(doc["summary"]["ERROR"] + doc["summary"]["WARN"], len(doc["findings"]))

    def test_csv_output_header(self):
        code, out, _ = run("--format", "csv", "check", DEVICES, "--today", "2026-12-01")
        self.assertEqual(code, 1)
        self.assertEqual(out.splitlines()[0], "di,id,severity,field,message")

    def test_samples_table_gives_exact_ids(self):
        # JSON pairs (di, id) must equal the expected table mapped to each row's DI.
        dev_di = [r["primary_di"] for r in samples.devices()]
        pkg_di = [r["package_di"] for r in samples.packages()]
        expected = {(dev_di[n - 1], i) for n, ids in EXPECTED_DEVICES.items() for i in ids}
        expected |= {(pkg_di[n - 1], i) for n, ids in EXPECTED_PACKAGES.items() for i in ids}
        _, out, _ = run("check", DEVICES, "--packages", PACKAGES, "--format", "json", "--today", "2026-12-01")
        got = {(f["di"], f["id"]) for f in json.loads(out)["findings"]}
        self.assertEqual(got, expected)

    def test_crlf_input_and_demo(self):
        # A CRLF copy of the sample gives the same result as the LF copy.
        text = read_text(DEVICES).replace("\r\n", "\n")
        crlf = self.write("crlf.csv", text, "\r\n")
        lf = self.write("lf.csv", text)
        self.assertEqual(run("check", crlf, "--today", "2026-12-01")[1], run("check", lf, "--today", "2026-12-01")[1])
        code, out, _ = run("demo")
        self.assertEqual(code, 1)
        self.assertIn("09520000000036: GUD002 ERROR primary_di: GS1 check digit is 6, expected 5", out)
        self.assertIn("    29520000000015  Case  x4  (40 units)", out)


if __name__ == "__main__":
    unittest.main()
