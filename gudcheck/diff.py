"""Compare two device exports by primary_di (DIF001 and DIF002)."""

from gudcheck.rules import Finding, WARN, INFO

# Fields where a change may need a new DI.
NEW_DI_FIELDS = ["issuing_agency", "brand_name", "version_model", "device_count", "labeler_duns",
                 "sterile_packaged", "latex_required"]
NEW_DI_MESSAGE = "change may need a new DI; check the current GUDID guidance"


def _by_di(rows):
    out = {}
    for n, r in enumerate(rows, start=1):
        di = r.get("primary_di") or ""
        if di and di not in out:  # first row wins for a duplicate DI
            out[di] = (n, r)
    return out


def diff_rows(old_rows, new_rows):
    """Return (findings, added_dis, removed_dis)."""
    old, new = _by_di(old_rows), _by_di(new_rows)
    findings = []
    for di in sorted(set(old) & set(new)):
        o, (n, r) = old[di][1], new[di]
        for field in sorted(set(o) | set(r)):
            if field is None:
                continue
            a, b = o.get(field) or "", r.get(field) or ""
            if a == b:
                continue
            change = "%r -> %r" % (a, b)
            if field in NEW_DI_FIELDS:
                findings.append(Finding(di, "DIF002", WARN, field, "%s; %s" % (change, NEW_DI_MESSAGE), n))
            else:
                findings.append(Finding(di, "DIF001", INFO, field, "changed " + change, n))
    added = sorted(set(new) - set(old))
    removed = sorted(set(old) - set(new))
    return findings, added, removed
