"""Read-only pin-level RLC reporting. No file access, cache, or model execution."""

import math

COLUMNS = ["Component", "Pin", "Term", "Unit", "Typ", "Min", "Max", "Source", "Line"]
TERMS = {"r": ("ohm", 1.0), "l": ("nH", 1e9), "c": ("pF", 1e12)}


def _values(parse, term, tokens):
    """Keep explicit zero, preserve missing corners, and reject invalid units and overflow."""
    values = []
    for token in tokens:
        value = parse(token, term + "_pin")
        if value is None:
            values.append(None)
            continue
        scaled = value * TERMS[term][1]
        if value < 0 or not math.isfinite(scaled):
            raise ValueError("invalid passive value")
        values.append(format(scaled, ".12g") if scaled else "0")
    if values[0] is None:
        raise ValueError("missing typical value")
    return values


def _defaults(component, parse):
    """A defect in one named default never shifts another field into its place."""
    sections = component["rlc_defaults"]
    if len(sections) != 1:
        reason = "Duplicate [Package]" if sections else "No [Package]"
        return {}, reason
    header, line, rows = sections[0]
    if header:
        return {}, "Invalid [Package]"
    result = {}
    for number, text in rows:
        key, *values = text.split()
        key = key.lower()
        if key not in ("r_pkg", "l_pkg", "c_pkg"):
            return {}, "Invalid [Package]"
        term = key[0]
        if term in result:
            result[term] = (None, None, None, "Duplicate " + key, number)
            continue
        try:
            if len(values) != 3:
                raise ValueError("expected three corners")
            typ, low, high = _values(parse, term, values)
            result[term] = (typ, low, high, "[Package]", number)
        except ValueError:
            result[term] = (None, None, None, "Invalid " + key, number)
    return result, ""


def _resolve(pin, term, defaults, problem, parse):
    if problem:
        return None, None, None, problem, None
    value = pin["rlc_fields"].get(term + "_pin")
    if value is not None and value.lower() != "na":
        try:
            (typ,) = _values(parse, term, [value])
            return typ, None, None, "[Pin]", pin["line"]
        except ValueError:
            # Malformed text is not a request for the package default.
            return None, None, None, "Invalid " + term + "_pin", pin["line"]
    return defaults.get(term, (None, None, None, "Missing " + term + "_pkg", None))


def rows(db, visible, parse):
    """Report each physical pin once on the current catalog page, even for selectors."""
    seen = set()
    cache = {}
    # A more detailed description may supersede these lumped values. Do not flatten it.
    complex_group = any(q["section"] == "interconnect model group" for q in db["opaque_blocks"])
    for name, positive, negative in visible:
        component = db["components"][name]
        if name not in cache:
            if complex_group or "package model" in component["sections"]:
                cache[name] = ({}, "Detailed model")
            else:
                cache[name] = _defaults(component, parse)
        defaults, problem = cache[name]
        for key in (positive, negative):
            if key is None or (name, key) in seen:
                continue
            seen.add((name, key))
            pin = component["pins"][key]
            for term, (unit, _) in TERMS.items():
                values = _resolve(pin, term, defaults, problem, parse)
                yield [name, key, term.upper(), unit, *values]
