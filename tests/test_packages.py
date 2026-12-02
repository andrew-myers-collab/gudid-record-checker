import unittest

from gudcheck.packages import check_packages, tree_lines
from gudcheck.samples import _clean

DEV = "09520000000011"
BOX = "19520000000018"
CASE = "29520000000015"


def devices():
    return [_clean(1, DEV, "GS1", "DEMO Probe")]


def pkg(di, contains, qty=10, agency="GS1", ptype="Box", disc=""):
    return {"package_di": di, "issuing_agency": agency, "contains_di": contains, "quantity": str(qty),
            "package_type": ptype, "discontinue_date": disc}


def found(packages, devs=None):
    return [(f.id, f.di) for f in check_packages(devs or devices(), packages)]


class PackageTests(unittest.TestCase):
    def test_clean_tree_is_silent(self):
        self.assertEqual(found([pkg(BOX, DEV), pkg(CASE, BOX, 4, ptype="Case")]), [])

    def test_pkg001_bad_di_or_primary(self):
        self.assertEqual(found([pkg("19520000000019", DEV)]), [("PKG001", "19520000000019")])
        self.assertIn(("PKG001", DEV), found([pkg(DEV, DEV)]))

    def test_pkg002_unknown_contents(self):
        self.assertEqual(found([pkg(BOX, "09520000000998")]), [("PKG002", BOX)])

    def test_pkg003_quantity(self):
        self.assertEqual(found([pkg(BOX, DEV, 1)]), [("PKG003", BOX)])

    def test_pkg004_loop_named(self):
        result = check_packages(devices(), [pkg(BOX, CASE), pkg(CASE, BOX)])
        self.assertEqual([f.id for f in result], ["PKG004"])
        self.assertEqual(result[0].message, "loop: %s -> %s -> %s" % (BOX, CASE, BOX))

    def test_pkg005_duplicate(self):
        result = check_packages(devices(), [pkg(BOX, DEV), pkg(BOX, DEV)])
        self.assertEqual([(f.id, f.row) for f in result], [("PKG005", 2)])

    def test_pkg006_agency_differs(self):
        self.assertEqual(found([pkg("A999DEMO10013", DEV, agency="HIBCC")]), [("PKG006", "A999DEMO10013")])

    def test_pkg007_last_active_package(self):
        self.assertEqual(found([pkg(BOX, DEV, disc="2026-06-30")]), [("PKG007", BOX)])
        # Silent when another package of the device is still active.
        self.assertEqual(found([pkg(BOX, DEV, disc="2026-06-30"), pkg("19520000000025", DEV)]), [])

    def test_tree_totals(self):
        lines = tree_lines(DEV, [pkg(CASE, BOX, 4, ptype="Case"), pkg(BOX, DEV, 10)])
        self.assertEqual(lines, [
            "Package tree " + DEV,
            "  %s  Box  x10  (10 units)" % BOX,
            "    %s  Case  x4  (40 units)" % CASE,
        ])


if __name__ == "__main__":
    unittest.main()
