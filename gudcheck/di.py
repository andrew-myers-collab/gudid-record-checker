"""Device identifier (DI) form checks for the three FDA-accredited issuing agencies.

Each check function returns None when the DI is good, or a short message when it is bad.
"""

import re

AGENCIES = ("GS1", "HIBCC", "ICCBBA")

# HIBCC modulo 43 character values: 0-9, A-Z, then seven symbols.
MOD43_CHARS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ-. $/+%"

_HIBCC_DI = re.compile(r"^[A-Z][A-Z0-9]{3}[A-Z0-9]{1,18}[0-9]$")
_ICCBBA_DI = re.compile(r"^[A-Z0-9]{16}$")


def gs1_check_digit(body):
    """Return the GS1 mod 10 check digit for a string of digits (weights 3,1,3,... from the right)."""
    total = 0
    for i, ch in enumerate(reversed(body)):
        total += int(ch) * (3 if i % 2 == 0 else 1)
    return (10 - total % 10) % 10


def gs1(body13):
    """Return a full GTIN-14 for a 13-digit body (used to build synthetic data)."""
    return body13 + str(gs1_check_digit(body13))


def check_gs1(di):
    if not di.isdigit() or not di.isascii():
        return "GS1 DI must contain digits only"
    if len(di) != 14:
        return "GS1 DI must be 14 digits, found %d" % len(di)
    expected = gs1_check_digit(di[:13])
    if int(di[13]) != expected:
        return "GS1 check digit is %s, expected %d" % (di[13], expected)
    return None


def check_hibcc(di):
    if not 6 <= len(di) <= 23:
        return "HIBCC DI must be 6 to 23 characters, found %d" % len(di)
    if not ("A" <= di[0] <= "Z"):
        return "HIBCC LIC must start with a letter A-Z"
    if not _HIBCC_DI.match(di):
        return "HIBCC DI must be LIC (4) + PCN (1-18, A-Z/0-9) + unit of measure (1 digit)"
    return None


def hibcc_mod43(text):
    """Return the modulo 43 check character for text (all characters before the check character)."""
    total = 0
    for ch in text:
        value = MOD43_CHARS.find(ch)
        if value < 0:
            raise ValueError("character %r is not in the HIBCC modulo 43 set" % ch)
        total += value
    return MOD43_CHARS[total % 43]


def check_hibcc_label(label):
    """Check the label form '+...C' where C is the modulo 43 check character."""
    if len(label) < 3 or not label.startswith("+"):
        return "HIBCC label form must start with '+' and end with a check character"
    try:
        expected = hibcc_mod43(label[:-1])
    except ValueError as exc:
        return str(exc)
    if label[-1] != expected:
        return "HIBCC check character is %s, expected %s" % (label[-1], expected)
    return None


def check_iccbba(di):
    if not _ICCBBA_DI.match(di):
        return "ICCBBA DI must be exactly 16 characters A-Z/0-9, found %d characters" % len(di)
    return None


_CHECKS = {"GS1": check_gs1, "HIBCC": check_hibcc, "ICCBBA": check_iccbba}


def check_di(agency, di):
    """Check a DI for its agency. Returns None when good. Unknown agency returns a message."""
    func = _CHECKS.get(agency)
    if func is None:
        return "issuing agency %r is not one of %s" % (agency, ", ".join(AGENCIES))
    return func(di)
