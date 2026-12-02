"""Command line: python -m gudcheck <command>.

Exit codes: 0 = no ERROR, 1 = one or more ERROR, 2 = usage error, unreadable file, or bad header.
"""

import argparse
import sys
from datetime import date

from gudcheck import samples
from gudcheck.csvio import (InputError, format_findings, load_devices, load_packages, parse_csv_text,
                            rows_to_csv)
from gudcheck.diff import diff_rows
from gudcheck.packages import PACKAGE_COLUMNS, all_trees, check_packages, tree_lines
from gudcheck.rules import DEVICE_COLUMNS, DEVICE_OPTIONAL_COLUMNS, ERROR, check_devices, parse_date

DEMO_TODAY = "2026-12-01"  # fixed date so the demo output does not change from day to day


def _exit_code(findings):
    return 1 if any(f.severity == ERROR for f in findings) else 0


def run_check(devices, packages, fmt, today):
    findings = check_devices(devices, today)
    if packages is not None:
        findings += check_packages(devices, packages)
    return format_findings(findings, fmt, len(devices), "GUDID record check"), _exit_code(findings)


def run_packages(devices, packages, fmt):
    findings = check_packages(devices, packages)
    trees = all_trees(devices, packages)
    return (format_findings(findings, fmt, len(packages), "GUDID package check", trees),
            _exit_code(findings))


def run_diff(old, new, fmt):
    findings, added, removed = diff_rows(old, new)
    lines = ["Added DI: " + di for di in added] + ["Removed DI: " + di for di in removed]
    text = format_findings(findings, fmt, len(new), "GUDID record diff", lines,
                           {"added": added, "removed": removed})
    return text, _exit_code(findings)


def run_demo(today):
    """Run check, one package tree, and diff on the built-in synthetic set (text output only)."""
    cols = DEVICE_COLUMNS + DEVICE_OPTIONAL_COLUMNS
    dev = parse_csv_text(rows_to_csv(samples.devices(), cols), DEVICE_COLUMNS, DEVICE_OPTIONAL_COLUMNS, "devices")
    pkg = parse_csv_text(rows_to_csv(samples.packages(), PACKAGE_COLUMNS), PACKAGE_COLUMNS, (), "packages")
    v2 = parse_csv_text(rows_to_csv(samples.devices_v2(), cols), DEVICE_COLUMNS, DEVICE_OPTIONAL_COLUMNS, "v2")
    out, code = run_check(dev, pkg, "text", today)
    tree = "\n".join(tree_lines(dev[0]["primary_di"], pkg)) + "\n"
    diff_out, _ = run_diff(dev, v2, "text")
    return "\n".join([out, tree, diff_out]), code


def _today(text):
    if text is None:
        return date.today()
    d = parse_date(text)
    if d is None:
        raise argparse.ArgumentTypeError("--today must be a real YYYY-MM-DD date")
    return d


def build_parser():
    common = argparse.ArgumentParser(add_help=False)
    # SUPPRESS keeps a value given before the command when the command does not repeat it.
    common.add_argument("--format", choices=["text", "json", "csv"], default=argparse.SUPPRESS)
    common.add_argument("--today", default=argparse.SUPPRESS, help="date for GUD017 (YYYY-MM-DD)")

    p = argparse.ArgumentParser(prog="gudcheck", description="Offline checks for GUDID DI records in CSV form.")
    p.add_argument("--format", choices=["text", "json", "csv"], default="text")
    p.add_argument("--today", default=None, help="date for GUD017 (YYYY-MM-DD); default is the system date")
    sub = p.add_subparsers(dest="command", required=True)

    c = sub.add_parser("check", parents=[common], help="all record rules, plus package rules when given")
    c.add_argument("devices")
    c.add_argument("--packages")
    k = sub.add_parser("packages", parents=[common], help="package rules and a tree per primary DI")
    k.add_argument("devices")
    k.add_argument("packages")
    d = sub.add_parser("diff", parents=[common], help="field changes per primary DI")
    d.add_argument("old")
    d.add_argument("new")
    s = sub.add_parser("sample-data", parents=[common], help="write the synthetic sample set")
    s.add_argument("--out", default="samples")
    sub.add_parser("demo", parents=[common], help="run all commands on the built-in set (text only)")
    return p


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        today = _today(args.today if args.today is not None else (DEMO_TODAY if args.command == "demo" else None))
    except argparse.ArgumentTypeError as exc:
        parser.error(str(exc))
    try:
        if args.command == "check":
            pkg = load_packages(args.packages) if args.packages else None
            out, code = run_check(load_devices(args.devices), pkg, args.format, today)
        elif args.command == "packages":
            out, code = run_packages(load_devices(args.devices), load_packages(args.packages), args.format)
        elif args.command == "diff":
            out, code = run_diff(load_devices(args.old), load_devices(args.new), args.format)
        elif args.command == "sample-data":
            out, code = "".join("wrote %s\n" % path for path in samples.write_samples(args.out)), 0
        else:
            out, code = run_demo(today)
    except InputError as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2
    sys.stdout.write(out)
    return code
