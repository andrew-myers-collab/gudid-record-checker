import unittest

from gudcheck.di import check_gs1, check_hibcc, check_iccbba, hibcc_mod43, check_hibcc_label


class GS1Tests(unittest.TestCase):
    def test_good_check_digit(self):
        self.assertIsNone(check_gs1("09520000000011"))

    def test_bad_check_digit_gives_expected(self):
        self.assertEqual(check_gs1("09520000000036"), "GS1 check digit is 6, expected 5")

    def test_13_digits(self):
        self.assertIn("14 digits", check_gs1("0952000000001"))

    def test_letters(self):
        self.assertIn("digits only", check_gs1("0952000000001A"))


class HIBCCTests(unittest.TestCase):
    def test_length_bounds(self):
        self.assertIsNone(check_hibcc("A9991" + "1"))          # 6 characters
        self.assertIsNone(check_hibcc("A999" + "P" * 18 + "1"))  # 23 characters
        self.assertIn("6 to 23", check_hibcc("A9991"))
        self.assertIn("6 to 23", check_hibcc("A999" + "P" * 19 + "1"))

    def test_lic_first_char_letter(self):
        self.assertIn("start with a letter", check_hibcc("9999DEMO1"))

    def test_mod43_vector(self):
        # HIBCC Appendix B test vector.
        self.assertEqual(hibcc_mod43("+A123BJC5D6E71"), "G")
        self.assertIsNone(check_hibcc_label("+A123BJC5D6E71G"))
        self.assertIn("expected G", check_hibcc_label("+A123BJC5D6E71H"))


class ICCBBATests(unittest.TestCase):
    def test_length(self):
        self.assertIsNone(check_iccbba("A9999DEMO0000001"))
        self.assertIsNotNone(check_iccbba("A9999DEMO000001"))
        self.assertIsNotNone(check_iccbba("A9999DEMO00000011"))


if __name__ == "__main__":
    unittest.main()
