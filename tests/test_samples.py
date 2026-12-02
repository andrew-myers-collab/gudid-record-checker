import os
import unittest
from datetime import date

from gudcheck import samples
from gudcheck.csvio import load_devices, load_packages
from gudcheck.packages import check_packages
from gudcheck.rules import check_devices

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAMPLES = os.path.join(ROOT, "samples")
TODAY = date(2026, 12, 1)

# Expected rule IDs per sample devices row (1-based data row).
EXPECTED_DEVICES = {
    1: set(), 2: set(), 3: set(),
    4: {"GUD002"},
    5: {"GUD003"},
    6: {"GUD006"},
    7: {"GUD007"},
    8: {"GUD008"},
    9: {"GUD010", "GUD014"},
    10: {"GUD012"},
    11: {"GUD013"},
    12: {"GUD015"},
    13: {"GUD016"},
    14: {"GUD004"},
}

# Expected rule IDs per sample packages row.
EXPECTED_PACKAGES = {
    1: set(), 2: set(), 3: {"PKG002"}, 4: {"PKG003"}, 5: {"PKG004"}, 6: set(),
    7: set(), 8: {"PKG005"}, 9: set(), 10: set(),
}


def by_row(findings, count):
    out = {n: set() for n in range(1, count + 1)}
    for f in findings:
        out[f.row].add(f.id)
    return out


class SampleTests(unittest.TestCase):
    def test_each_device_row_gives_exact_ids(self):
        rows = load_devices(os.path.join(SAMPLES, "devices.csv"))
        self.assertEqual(len(rows), 14)
        self.assertEqual(by_row(check_devices(rows, TODAY), 14), EXPECTED_DEVICES)

    def test_each_package_row_gives_exact_ids(self):
        devs = load_devices(os.path.join(SAMPLES, "devices.csv"))
        pkgs = load_packages(os.path.join(SAMPLES, "packages.csv"))
        self.assertEqual(len(pkgs), 10)
        self.assertEqual(by_row(check_packages(devs, pkgs), 10), EXPECTED_PACKAGES)

    def test_committed_files_match_generator(self):
        # Compare parsed rows, so LF and CRLF checkouts both pass.
        self.assertEqual(load_devices(os.path.join(SAMPLES, "devices.csv")), samples.devices())
        self.assertEqual(load_packages(os.path.join(SAMPLES, "packages.csv")), samples.packages())
        self.assertEqual(load_devices(os.path.join(SAMPLES, "devices_v2.csv")), samples.devices_v2())


if __name__ == "__main__":
    unittest.main()
