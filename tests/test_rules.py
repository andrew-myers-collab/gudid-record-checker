import unittest
from datetime import date

from gudcheck.rules import check_devices
from gudcheck.samples import _clean

TODAY = date(2026, 12, 1)


def clean():
    return _clean(1, "09520000000011", "GS1", "DEMO Probe")


def ids(rows):
    return sorted({f.id for f in check_devices(rows, TODAY)})


class RuleTests(unittest.TestCase):
    def assertFires(self, rule, **changes):
        """The rule fires on the changed row and is silent on the clean row."""
        self.assertNotIn(rule, ids([clean()]))
        row = clean()
        row.update(changes)
        self.assertIn(rule, ids([row]))

    def test_clean_row_is_silent(self):
        self.assertEqual(ids([clean()]), [])

    def test_gud001_required_empty(self):
        self.assertFires("GUD001", brand_name="")

    def test_gud002_di_form(self):
        self.assertFires("GUD002", primary_di="09520000000012")

    def test_gud002_hibcc_label(self):
        row = _clean(2, "A999DEMO10011", "HIBCC", "DEMO Tray")
        row["hibcc_label_form"] = "+A999DEMO10011Z"
        self.assertEqual(ids([row]), ["GUD002"])

    def test_gud003_length(self):
        self.assertFires("GUD003", version_model="V" * 41)

    def test_gud004_allowed_values(self):
        self.assertFires("GUD004", rx="yes")
        self.assertFires("GUD004", publish_date="2026-02-30")
        self.assertFires("GUD004", sterilization_method="Boiled", sterilize_before_use="Y")

    def test_gud005_codes(self):
        self.assertFires("GUD005", labeler_duns="12345")
        self.assertFires("GUD005", gmdn_code="1234")
        self.assertFires("GUD005", product_code="AB1")

    def test_gud006_distribution(self):
        self.assertFires("GUD006", distribution_status="Not in Commercial Distribution")
        self.assertFires("GUD006", distribution_end_date="2027-01-01")

    def test_gud007_rx_otc(self):
        self.assertFires("GUD007", rx="N", otc="N")

    def test_gud008_sterilization(self):
        self.assertFires("GUD008", sterilize_before_use="Y")
        self.assertFires("GUD008", sterilization_method="Radiation")

    def test_gud009_device_count(self):
        self.assertFires("GUD009", device_count="0")

    def test_gud010_unit_of_use(self):
        self.assertFires("GUD010", device_count="10")

    def test_gud011_unit_of_use_form(self):
        self.assertFires("GUD011", unit_of_use_di="09520000000011")
        self.assertFires("GUD011", unit_of_use_di="09520000000029", device_count="2")

    def test_gud012_premarket(self):
        self.assertFires("GUD012", premarket_exempt="N")
        self.assertFires("GUD012", premarket_number="K12345")
        row = clean()
        row.update(premarket_exempt="N", premarket_number="DEN999999")
        self.assertEqual(ids([row]), [])

    def test_gud013_hctp(self):
        self.assertFires("GUD013", hctp="Y")
        self.assertFires("GUD013", pi_donation_id="Y")

    def test_gud014_no_pi(self):
        self.assertFires("GUD014", pi_lot="N", pi_exp_date="N")

    def test_gud015_direct_marking(self):
        self.assertFires("GUD015", dm_subject="Y", dm_di_different="Y")

    def test_gud016_duplicate(self):
        found = check_devices([clean(), clean()], TODAY)
        self.assertEqual([(f.id, f.row) for f in found], [("GUD016", 2)])

    def test_gud017_publish_date(self):
        self.assertFires("GUD017", publish_date="2026-11-30")

    def test_gud018_email(self):
        self.assertFires("GUD018", contact_email="not-an-email")


if __name__ == "__main__":
    unittest.main()
