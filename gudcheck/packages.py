"""Package hierarchy rules PKG001-PKG007 and the package tree print."""

from gudcheck.di import check_di, AGENCIES
from gudcheck.rules import Finding, ERROR, WARN, IN_DIST, is_int_at_least

PACKAGE_COLUMNS = ["package_di", "issuing_agency", "contains_di", "quantity", "package_type",
                   "discontinue_date"]


def _val(row, key):
    return row.get(key) or ""


def find_cycles(edges):
    """Return each cycle in the graph once, as a list of nodes that starts at its smallest node.

    edges maps a node to a list of child nodes. Depth-first search with a path stack.
    """
    cycles = []
    seen_keys = set()
    state = {}  # 1 = on the current path, 2 = done

    def visit(node, path):
        state[node] = 1
        path.append(node)
        for child in edges.get(node, []):
            if state.get(child) == 1:
                loop = path[path.index(child):]
                start = loop.index(min(loop))
                loop = loop[start:] + loop[:start]
                key = tuple(loop)
                if key not in seen_keys:
                    seen_keys.add(key)
                    cycles.append(loop)
            elif child not in state:
                visit(child, path)
        path.pop()
        state[node] = 2

    for node in sorted(edges):
        if node not in state:
            visit(node, [])
    return cycles


def device_of(package_di, contains, primary, limit=50):
    """Follow contains_di links up to a primary DI. Returns None for a loop or a dead end."""
    node = package_di
    for _ in range(limit):
        if node in primary:
            return node
        if node not in contains:
            return None
        node = contains[node]
    return None


def check_packages(devices, packages):
    """Return package findings. devices and packages are lists of row dicts."""
    out = []
    primary = {}
    for d in devices:
        primary.setdefault(_val(d, "primary_di"), d)
    primary.pop("", None)

    contains = {}  # first row per package DI
    agency_of = {di: _val(d, "issuing_agency") for di, d in primary.items()}
    edges = {}
    first_row = {}
    for n, p in enumerate(packages, start=1):
        pdi = _val(p, "package_di")
        contains.setdefault(pdi, _val(p, "contains_di"))
        agency_of.setdefault(pdi, _val(p, "issuing_agency"))
        edges.setdefault(pdi, []).append(_val(p, "contains_di"))
        first_row.setdefault(pdi, n)

    for n, p in enumerate(packages, start=1):
        pdi, agency = _val(p, "package_di"), _val(p, "issuing_agency")
        cdi, qty = _val(p, "contains_di"), _val(p, "quantity")

        def add(rule, sev, field, msg):
            out.append(Finding(pdi, rule, sev, field, msg, n))

        # PKG001: package DI form, and not a primary DI.
        if pdi in primary:
            add("PKG001", ERROR, "package_di", "package_di equals a primary DI")
        elif agency not in AGENCIES:
            add("PKG001", ERROR, "package_di",
                "issuing_agency %r is not one of %s" % (agency, ", ".join(AGENCIES)))
        else:
            msg = check_di(agency, pdi)
            if msg:
                add("PKG001", ERROR, "package_di", msg)

        # PKG002: contained DI must exist.
        if cdi not in primary and cdi not in contains:
            add("PKG002", ERROR, "contains_di",
                "contains_di %r is neither a primary DI nor a package DI" % cdi)

        # PKG003: a package holds more than one of its contents.
        if not is_int_at_least(qty, 2):
            add("PKG003", ERROR, "quantity", "quantity %r is not an integer >= 2" % qty)

        # PKG005: duplicate package DI.
        if first_row[pdi] != n:
            add("PKG005", ERROR, "package_di",
                "duplicate package_di; first seen in data row %d" % first_row[pdi])

        # PKG006: agency of package and contents differ.
        child_agency = agency_of.get(cdi)
        if child_agency and child_agency != agency:
            add("PKG006", WARN, "issuing_agency",
                "package agency %s differs from contained DI agency %s" % (agency, child_agency))

    # PKG004: loops in the contains graph, reported once on the smallest DI in the loop.
    for loop in find_cycles(edges):
        head = loop[0]
        out.append(Finding(head, "PKG004", ERROR, "contains_di",
                           "loop: " + " -> ".join(loop + [head]), first_row.get(head, 0)))

    # PKG007: discontinued package that leaves an in-distribution device with no active package.
    device_rows = {}
    for n, p in enumerate(packages, start=1):
        dev = device_of(_val(p, "package_di"), contains, primary)
        if dev:
            device_rows.setdefault(dev, []).append((n, p))
    for dev, items in device_rows.items():
        if _val(primary[dev], "distribution_status") != IN_DIST:
            continue
        for n, p in items:
            if not _val(p, "discontinue_date"):
                continue
            others_active = any(not _val(q, "discontinue_date") for m, q in items if m != n)
            if not others_active:
                out.append(Finding(_val(p, "package_di"), "PKG007", WARN, "discontinue_date",
                                   "device %s is In Commercial Distribution but has no other active package"
                                   % dev, n))
    return out


def tree_lines(primary_di, packages):
    """Return text lines for the package tree under one primary DI.

    Children are sorted by DI; units are the product of quantities down the tree.
    """
    children = {}
    for p in packages:
        children.setdefault(_val(p, "contains_di"), []).append(p)
    lines = ["Package tree %s" % primary_di]

    def walk(di, units, depth, path):
        for p in sorted(children.get(di, []), key=lambda r: _val(r, "package_di")):
            pdi, qty = _val(p, "package_di"), _val(p, "quantity")
            total = units * int(qty) if units is not None and qty.isdigit() and qty.isascii() else None
            shown = "?" if total is None else str(total)
            lines.append("%s%s  %s  x%s  (%s units)" % ("  " * depth, pdi, _val(p, "package_type"), qty, shown))
            if pdi not in path:  # stop at a loop
                walk(pdi, total, depth + 1, path | {pdi})

    walk(primary_di, 1, 1, {primary_di})
    return lines


def all_trees(devices, packages):
    """Return tree lines for each primary DI that has at least one package, sorted by DI."""
    has_pkg = {_val(p, "contains_di") for p in packages}
    dis = sorted({_val(d, "primary_di") for d in devices} & has_pkg)
    lines = []
    for di in dis:
        lines.extend(tree_lines(di, packages))
    return lines
