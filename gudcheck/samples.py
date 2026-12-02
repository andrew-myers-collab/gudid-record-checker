"""Synthetic sample data. All names, DIs, and DUNS values are fake.

GS1 DIs use prefix 952, which GS1 reserves for demonstrations. Brand names start with DEMO.
"""

import os

from gudcheck.di import gs1, hibcc_mod43
from gudcheck.rules import DEVICE_COLUMNS, DEVICE_OPTIONAL_COLUMNS
from gudcheck.packages import PACKAGE_COLUMNS
from gudcheck.csvio import rows_to_csv

DEVICE_HEADER = DEVICE_COLUMNS + DEVICE_OPTIONAL_COLUMNS


def _gs1_device(n):
    """GS1 DI for a sample number: 0952 + 0000000 + two digits + check digit."""
    return gs1("09520000000%02d" % n)


HIBCC_DI = "A999DEMO10011"
ICCBBA_DI = "A9999DEMO0000001"


def _clean(row_no, di, agency, brand):
    return {
        "primary_di": di, "issuing_agency": agency, "publish_date": "2026-12-01",
        "distribution_status": "In Commercial Distribution", "distribution_end_date": "",
        "brand_name": brand, "version_model": "DM-%d00" % row_no, "catalog_number": "DM-%d00-C" % row_no,
        "device_description": "Synthetic demonstration device %03d" % row_no,
        "labeler_duns": "%09d" % row_no, "device_count": "1", "unit_of_use_di": "",
        "pi_lot": "Y", "pi_serial": "N", "pi_mfg_date": "N", "pi_exp_date": "Y", "pi_donation_id": "N",
        "kit": "N", "combination_product": "N", "hctp": "N", "single_use": "Y", "rx": "Y", "otc": "N",
        "mri_status": "MR Safe", "latex_required": "N", "sterile_packaged": "Y",
        "sterilize_before_use": "N", "sterilization_method": "", "product_code": "",
        "premarket_number": "", "premarket_exempt": "Y", "gmdn_code": "",
        "dm_subject": "N", "dm_di_different": "N", "dm_di": "",
        "contact_email": "labeling@example.com", "hibcc_label_form": "",
    }


def devices():
    """Return the 14 sample device rows (row 001 first)."""
    rows = []
    r = _clean(1, _gs1_device(1), "GS1", "DEMO Probe")
    r.update(version_model="DM-100", catalog_number="DM-100-C")
    rows.append(r)

    r = _clean(2, HIBCC_DI, "HIBCC", "DEMO Tray")
    r.update(sterilize_before_use="Y", sterilization_method="Moist Heat or Steam", sterile_packaged="N",
             hibcc_label_form="+" + HIBCC_DI + hibcc_mod43("+" + HIBCC_DI))
    rows.append(r)

    r = _clean(3, ICCBBA_DI, "ICCBBA", "DEMO Graft")
    r.update(hctp="Y", pi_donation_id="Y", pi_serial="Y")
    rows.append(r)

    # 004: GS1 DI with a wrong check digit (body 0952000000003 needs 5).
    rows.append(_clean(4, "09520000000036", "GS1", "DEMO Clamp"))

    planted = {
        5: dict(brand_name="DEMO " + "X" * 76),                                        # GUD003
        6: dict(distribution_status="Not in Commercial Distribution"),                  # GUD006
        7: dict(rx="N", otc="N"),                                                       # GUD007
        8: dict(sterilize_before_use="Y"),                                              # GUD008
        9: dict(device_count="5", pi_lot="N", pi_exp_date="N"),                         # GUD010, GUD014
        10: dict(premarket_exempt="N", premarket_number="K12345"),                      # GUD012
        11: dict(hctp="Y", pi_donation_id="N"),                                         # GUD013
        12: dict(dm_subject="Y", dm_di_different="Y"),                                  # GUD015
        14: dict(mri_status="MRI ok"),                                                  # GUD004
    }
    for n in range(5, 15):
        if n == 13:
            # 013: duplicate primary DI of row 001 (GUD016).
            r = dict(rows[0])
            r.update(labeler_duns="000000013")
        else:
            r = _clean(n, _gs1_device(n - 1), "GS1", "DEMO Device %03d" % n)
            r.update(planted[n])
        rows.append(r)
    return rows


def devices_v2():
    """Second export: brand_name of 001 changes (DIF002), catalog_number of 002 changes (DIF001)."""
    rows = [dict(r) for r in devices()]
    rows[0]["brand_name"] = "DEMO Probe Plus"
    rows[1]["catalog_number"] = "DM-200-C2"
    return rows


def packages():
    """Return the 10 sample package rows."""
    d = devices()

    def pkg(di, agency, contains, qty, ptype, disc=""):
        return {"package_di": di, "issuing_agency": agency, "contains_di": contains, "quantity": str(qty),
                "package_type": ptype, "discontinue_date": disc}

    box = gs1("1952000000001")
    loop_a, loop_b = gs1("1952000000005"), gs1("1952000000006")
    dup = gs1("1952000000007")
    return [
        pkg(box, "GS1", d[0]["primary_di"], 10, "Box"),                    # clean tree, level 1
        pkg(gs1("2952000000001"), "GS1", box, 4, "Case"),                 # clean tree, level 2
        pkg(gs1("1952000000002"), "GS1", gs1("0952000000099"), 10, "Box"),  # PKG002
        pkg(gs1("1952000000004"), "GS1", d[6]["primary_di"], 1, "Box"),   # PKG003
        pkg(loop_a, "GS1", loop_b, 2, "Box"),                             # PKG004 (A contains B)
        pkg(loop_b, "GS1", loop_a, 2, "Case"),                            # PKG004 (B contains A)
        pkg(dup, "GS1", d[7]["primary_di"], 5, "Box"),
        pkg(dup, "GS1", d[7]["primary_di"], 5, "Box"),                    # PKG005
        pkg("A999DEMO10013", "HIBCC", HIBCC_DI, 12, "Box"),
        pkg("A9999DEMO0000002", "ICCBBA", ICCBBA_DI, 6, "Box"),
    ]


def write_samples(out_dir):
    """Write devices.csv, packages.csv, and devices_v2.csv. Returns the file paths."""
    os.makedirs(out_dir, exist_ok=True)
    files = {
        "devices.csv": rows_to_csv(devices(), DEVICE_HEADER),
        "packages.csv": rows_to_csv(packages(), PACKAGE_COLUMNS),
        "devices_v2.csv": rows_to_csv(devices_v2(), DEVICE_HEADER),
    }
    paths = []
    for name, text in files.items():
        path = os.path.join(out_dir, name)
        with open(path, "w", encoding="utf-8", newline="") as fh:
            fh.write(text)
        paths.append(path)
    return paths
