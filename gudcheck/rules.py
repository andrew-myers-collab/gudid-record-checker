"""Record rules GUD001-GUD018 for devices.csv rows.

The rules encode a small, documented subset of the public GUDID Data Elements Reference Table.
"""

import re
from dataclasses import dataclass
from datetime import date

from gudcheck.di import check_di, check_hibcc_label, AGENCIES

DEVICE_COLUMNS = [
    "primary_di", "issuing_agency", "publish_date", "distribution_status", "distribution_end_date",
    "brand_name", "version_model", "catalog_number", "device_description", "labeler_duns",
    "device_count", "unit_of_use_di", "pi_lot", "pi_serial", "pi_mfg_date", "pi_exp_date",
    "pi_donation_id", "kit", "combination_product", "hctp", "single_use", "rx", "otc",
    "mri_status", "latex_required", "sterile_packaged", "sterilize_before_use",
    "sterilization_method", "product_code", "premarket_number", "premarket_exempt", "gmdn_code",
    "dm_subject", "dm_di_different", "dm_di", "contact_email",
]
DEVICE_OPTIONAL_COLUMNS = ["hibcc_label_form"]

REQUIRED_FIELDS = [
    "primary_di", "issuing_agency", "publish_date", "distribution_status", "brand_name",
    "version_model", "labeler_duns", "device_count", "device_description", "mri_status", "rx",
    "otc", "sterile_packaged", "sterilize_before_use", "kit", "combination_product", "single_use",
]

BOOLEAN_FIELDS = [
    "pi_lot", "pi_serial", "pi_mfg_date", "pi_exp_date", "pi_donation_id", "kit",
    "combination_product", "hctp", "single_use", "rx", "otc", "latex_required",
    "sterile_packaged", "sterilize_before_use", "premarket_exempt", "dm_subject", "dm_di_different",
]
DATE_FIELDS = ["publish_date", "distribution_end_date"]

IN_DIST = "In Commercial Distribution"
NOT_IN_DIST = "Not in Commercial Distribution"

ALLOWED = {
    "issuing_agency": list(AGENCIES),
    "distribution_status": [IN_DIST, NOT_IN_DIST],
    "mri_status": [
        "MR Safe", "MR Conditional", "MR Unsafe",
        "Labeling does not contain MRI Safety Information",
    ],
    # Subset of the GUDID sterilization method list.
    "sterilization_method": [
        "Moist Heat or Steam", "Ethylene Oxide", "Radiation", "Dry Heat", "Hydrogen Peroxide", "Other",
    ],
}

MAX_LENGTH = {"brand_name": 80, "version_model": 40, "catalog_number": 40, "device_description": 2000}

PI_FIELDS = ["pi_lot", "pi_serial", "pi_mfg_date", "pi_exp_date", "pi_donation_id"]

PREMARKET_RE = re.compile(r"^(K|P|DEN|H|BK|BP|BN)\d{6}$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

ERROR = "ERROR"
WARN = "WARN"
INFO = "INFO"


@dataclass
class Finding:
    di: str
    id: str
    severity: str
    field: str
    message: str
    row: int = 0  # 1-based data row in the input file; not part of the output

    def sort_key(self):
        return (self.di, self.id, self.field, self.row)

    def as_dict(self):
        return {"di": self.di, "id": self.id, "severity": self.severity,
                "field": self.field, "message": self.message}


def parse_date(text):
    """Return a date for a real YYYY-MM-DD value, else None."""
    if not DATE_RE.match(text):
        return None
    try:
        return date.fromisoformat(text)
    except ValueError:
        return None


def is_int_at_least(text, low):
    return text.isdigit() and text.isascii() and int(text) >= low


def check_row(row, today=None):
    """Return findings for one row. GUD016 (duplicates) is checked over the whole file."""
    out = []
    di = row.get("primary_di", "")

    def add(rule, sev, field, msg):
        out.append(Finding(di, rule, sev, field, msg))

    v = {k: (row.get(k) or "") for k in DEVICE_COLUMNS + DEVICE_OPTIONAL_COLUMNS}
    agency = v["issuing_agency"]
    agency_ok = agency in AGENCIES

    # GUD001: required fields.
    for f in REQUIRED_FIELDS:
        if v[f] == "":
            add("GUD001", ERROR, f, "required field is empty")

    # GUD002: DI form for the agency.
    if v["primary_di"] and agency_ok:
        msg = check_di(agency, v["primary_di"])
        if msg:
            add("GUD002", ERROR, "primary_di", msg)
    if agency == "HIBCC" and v["hibcc_label_form"]:
        msg = check_hibcc_label(v["hibcc_label_form"])
        if msg:
            add("GUD002", ERROR, "hibcc_label_form", msg)

    # GUD003: length limits.
    for f, limit in MAX_LENGTH.items():
        if len(v[f]) > limit:
            add("GUD003", ERROR, f, "length %d is over the limit of %d" % (len(v[f]), limit))

    # GUD004: booleans, dates, allowed values.
    for f in BOOLEAN_FIELDS:
        if v[f] and v[f] not in ("Y", "N"):
            add("GUD004", ERROR, f, "value %r is not Y or N" % v[f])
    for f in DATE_FIELDS:
        if v[f] and parse_date(v[f]) is None:
            add("GUD004", ERROR, f, "value %r is not a real YYYY-MM-DD date" % v[f])
    for f, allowed in ALLOWED.items():
        if v[f] and v[f] not in allowed:
            add("GUD004", ERROR, f, "value %r is not in the allowed list" % v[f])

    # GUD005: number and code forms.
    if v["labeler_duns"] and not (len(v["labeler_duns"]) == 9 and v["labeler_duns"].isdigit()):
        add("GUD005", ERROR, "labeler_duns", "DUNS must be 9 digits")
    if v["gmdn_code"] and not (len(v["gmdn_code"]) == 5 and v["gmdn_code"].isdigit()):
        add("GUD005", ERROR, "gmdn_code", "GMDN code must be 5 digits")
    if v["product_code"] and not re.fullmatch(r"[A-Z]{3}", v["product_code"]):
        add("GUD005", ERROR, "product_code", "FDA product code must be 3 letters A-Z")

    # GUD006: distribution status and end date agree.
    status, end = v["distribution_status"], v["distribution_end_date"]
    if status == NOT_IN_DIST and not end:
        add("GUD006", ERROR, "distribution_end_date",
            "end date is required when Not in Commercial Distribution")
    elif status == IN_DIST and end:
        add("GUD006", ERROR, "distribution_end_date",
            "end date is set while In Commercial Distribution")

    # GUD007: at least one of Rx and OTC.
    if v["rx"] == "N" and v["otc"] == "N":
        add("GUD007", ERROR, "rx", "rx and otc are both N; at least one must be Y")

    # GUD008: sterilization method agrees with sterilize_before_use.
    if v["sterilize_before_use"] == "Y" and not v["sterilization_method"]:
        add("GUD008", ERROR, "sterilization_method",
            "method is required when sterilize_before_use = Y")
    elif v["sterilize_before_use"] == "N" and v["sterilization_method"]:
        add("GUD008", ERROR, "sterilization_method",
            "method is set while sterilize_before_use = N")

    # GUD009 / GUD010: device count and unit of use DI.
    count = v["device_count"]
    if count and not is_int_at_least(count, 1):
        add("GUD009", ERROR, "device_count", "value %r is not an integer >= 1" % count)
    elif count and int(count) > 1 and not v["unit_of_use_di"]:
        add("GUD010", WARN, "unit_of_use_di",
            "device_count is %s but unit_of_use_di is empty" % count)

    # GUD011: unit of use DI form.
    uou = v["unit_of_use_di"]
    if uou:
        if uou == v["primary_di"]:
            add("GUD011", ERROR, "unit_of_use_di", "unit_of_use_di equals primary_di")
        elif agency_ok:
            msg = check_di(agency, uou)
            if msg:
                add("GUD011", ERROR, "unit_of_use_di", msg)

    # GUD012: premarket number.
    pm = v["premarket_number"]
    if v["premarket_exempt"] == "N" and not pm:
        add("GUD012", ERROR, "premarket_number", "required when premarket_exempt = N")
    elif pm and not PREMARKET_RE.match(pm):
        add("GUD012", ERROR, "premarket_number",
            "value %r does not match K/P/DEN/H/BK/BP/BN + 6 digits" % pm)

    # GUD013: HCT/P and donation ID agree.
    if v["hctp"] == "Y" and v["pi_donation_id"] == "N":
        add("GUD013", ERROR, "pi_donation_id", "hctp = Y but pi_donation_id = N")
    elif v["pi_donation_id"] == "Y" and v["hctp"] == "N":
        add("GUD013", ERROR, "pi_donation_id", "pi_donation_id = Y but hctp = N")

    # GUD014: no production identifier at all.
    if all(v[f] == "N" for f in PI_FIELDS):
        add("GUD014", WARN, "pi_lot",
            "no production identifier on the label; check this is intended")

    # GUD015: direct marking DI.
    if v["dm_subject"] == "Y" and v["dm_di_different"] == "Y":
        if not v["dm_di"] or v["dm_di"] == v["primary_di"]:
            add("GUD015", ERROR, "dm_di",
                "dm_di must be set and differ from primary_di when dm_di_different = Y")

    # GUD017: publish date in the past.
    pub = parse_date(v["publish_date"])
    if today is not None and pub is not None and pub < today:
        add("GUD017", WARN, "publish_date",
            "publish_date %s is earlier than %s" % (v["publish_date"], today.isoformat()))

    # GUD018: contact email form.
    if v["contact_email"] and not EMAIL_RE.match(v["contact_email"]):
        add("GUD018", WARN, "contact_email", "value does not look like an email address")

    return out


def check_devices(rows, today=None):
    """Return findings for all rows, with the 1-based row number set on each finding."""
    findings = []
    first_row = {}
    for n, row in enumerate(rows, start=1):
        for f in check_row(row, today):
            f.row = n
            findings.append(f)
        di = row.get("primary_di") or ""
        if di and di in first_row:
            findings.append(Finding(di, "GUD016", ERROR, "primary_di",
                                    "duplicate primary_di; first seen in data row %d" % first_row[di], n))
        else:
            first_row.setdefault(di, n)
    return findings
