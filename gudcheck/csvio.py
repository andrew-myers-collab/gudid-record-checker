"""CSV input with header checks, and text/JSON/CSV output of findings."""

import csv
import io
import json

from gudcheck.rules import DEVICE_COLUMNS, DEVICE_OPTIONAL_COLUMNS, ERROR, WARN
from gudcheck.packages import PACKAGE_COLUMNS

OUTPUT_COLUMNS = ["di", "id", "severity", "field", "message"]


class InputError(Exception):
    """A usage or input problem that ends the run with exit code 2."""


def parse_csv_text(text, required, optional=(), name="input"):
    """Parse CSV text, check the header, and return a list of row dicts (values stripped)."""
    reader = csv.DictReader(io.StringIO(text, newline=""))
    header = [h.strip() for h in (reader.fieldnames or [])]
    if not header:
        raise InputError("%s: file is empty or has no header row" % name)
    missing = [c for c in required if c not in header]
    unknown = [c for c in header if c not in required and c not in optional]
    if missing:
        raise InputError("%s: missing header column(s): %s" % (name, ", ".join(missing)))
    if unknown:
        raise InputError("%s: unknown header column(s): %s" % (name, ", ".join(unknown)))
    reader.fieldnames = header
    rows = []
    for n, raw in enumerate(reader, start=1):
        if None in raw:
            raise InputError("%s: data row %d has more values than the header" % (name, n))
        rows.append({k: (v or "").strip() for k, v in raw.items()})
    return rows


def read_text(path):
    try:
        with open(path, encoding="utf-8-sig", newline="") as fh:
            return fh.read()
    except (OSError, UnicodeDecodeError) as exc:
        raise InputError("cannot read %s: %s" % (path, exc))


def load_devices(path):
    return parse_csv_text(read_text(path), DEVICE_COLUMNS, DEVICE_OPTIONAL_COLUMNS, path)


def load_packages(path):
    return parse_csv_text(read_text(path), PACKAGE_COLUMNS, (), path)


def rows_to_csv(rows, columns):
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=columns, lineterminator="\n")
    writer.writeheader()
    for r in rows:
        writer.writerow({c: r.get(c, "") for c in columns})
    return buf.getvalue()


def summary(findings):
    return {sev: sum(1 for f in findings if f.severity == sev) for sev in (ERROR, WARN)}


def format_findings(findings, fmt, records, title, extra_lines=(), extra_json=None):
    """Return the report as a string in text, json, or csv form."""
    findings = sorted(findings, key=lambda f: f.sort_key())
    if fmt == "json":
        doc = {"records": records, "findings": [f.as_dict() for f in findings], "summary": summary(findings)}
        doc.update(extra_json or {})
        return json.dumps(doc, indent=2) + "\n"
    if fmt == "csv":
        return rows_to_csv([f.as_dict() for f in findings], OUTPUT_COLUMNS)
    counts = summary(findings)
    lines = ["%s: %d records, %d ERROR, %d WARN" % (title, records, counts[ERROR], counts[WARN])]
    for f in findings:
        lines.append("%s: %s %s %s: %s" % (f.di or "(no DI)", f.id, f.severity, f.field, f.message))
    lines.extend(extra_lines)
    return "\n".join(lines) + "\n"
