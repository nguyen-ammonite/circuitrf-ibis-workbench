"""Bounded, byte-only IBIS pin and model inventory. Never authorizes simulation."""

from hashlib import sha256
import math
import re

SCHEMA = "ibis.browse/1"
VERSIONS = ("4.0", "4.1", "4.2", "5.0", "5.1", "6.0", "6.1", "7.0", "7.1", "7.2")
LIMIT = 8 * 1024 * 1024
_SPECIAL = {"power", "gnd", "nc", "circuitcall"}
_NAME = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_+.#/@:()\[\]-]{0,39}")
_PIN = re.compile(r"(?=.{1,5}\Z)[A-Za-z0-9]+(?:_[A-Za-z0-9]+)*")
# [Component] permits spaces (IBIS 7.2, sec. 5). Other tokens retain their existing grammar.
_COMPONENT_LABEL = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_+.#/@:()\[\] -]{0,39}")
_KEY = re.compile(r"\[([A-Za-z0-9]+(?:[ _][A-Za-z0-9]+)*)\](?:[ \t]+(.*))?")
_COMMENT = re.compile(r"\[comment[ _]char\][ \t]+(.)_char(.*)", re.I)
_PLATFORM = re.compile(r"([A-Za-z][A-Za-z0-9.-]{0,47})_([A-Za-z][A-Za-z0-9.-]{0,47})_(32|64)")
_NUMBER = re.compile(r"([+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?)([A-Za-z]*)")
_SCALE = dict(zip("TGMkmunpf", (1e12, 1e9, 1e6, 1e3, 1e-3, 1e-6, 1e-9, 1e-12, 1e-15)))
_TYPES = {
    "Input": ("Rx",),
    "Input_ECL": ("Rx",),
    "I/O": ("Tx", "Rx"),
    "I/O_ECL": ("Tx", "Rx"),
    "I/O_open_drain": ("Tx", "Rx"),
    "I/O_open_sink": ("Tx", "Rx"),
    "I/O_open_source": ("Tx", "Rx"),
    "Output": ("Tx",),
    "3-state": ("Tx",),
    "3-state_ECL": ("Tx",),
    "Output_ECL": ("Tx",),
    "Open_drain": ("Tx",),
    "Open_sink": ("Tx",),
    "Open_source": ("Tx",),
    "Terminator": (),
    "Series": (),
    "Series_switch": (),
}
_TYPE_NAME = {v.lower(): v for v in _TYPES}
# Known boundaries only. Table bodies, files and external languages are never evaluated.
_HEADER = {
    "ibis ver",
    "file name",
    "file rev",
    "date",
    "source",
    "notes",
    "disclaimer",
    "copyright",
}
_COMPONENT = {
    "manufacturer",
    "package",
    "package model",
    "pin mapping",
    "series pin mapping",
    "series switch groups",
    "bus label",
    "die supply pads",
    "node declarations",
    "pin",
    "diff pin",
}
_ANALOG = {
    "temperature range",
    "voltage range",
    "pulldown",
    "pullup",
    "gnd clamp",
    "power clamp",
    "ramp",
    "rising waveform",
    "falling waveform",
    "model spec",
    "receiver thresholds",
    "add submodel",
    "pullup reference",
    "pulldown reference",
    "gnd clamp reference",
    "power clamp reference",
    "r series",
    "l series",
    "c series",
    "rl series",
    "lc series",
    "series current",
    "series mosfet",
    "rpower",
    "rgnd",
    "on",
    "off",
    "composite current",
    "iss o pulldown",
    "iss o pullup",
    "isso pu",
    "isso pd",
    "c comp corner",
    "c comp model",
    "ttgnd",
    "ttpower",
}
_OPAQUE = {
    "external model",
    "external circuit",
    "circuit call",
    "emi component",
    "emi model",
    "interconnect model group",
    "pdn model",
    "test data",
    "define package model",
}
_SPECIAL_BLOCK = {"algorithmic model"} | _OPAQUE
_KNOWN = (
    _HEADER
    | _COMPONENT
    | _ANALOG
    | _SPECIAL_BLOCK
    | {"component", "model selector", "model", "submodel", "submodel spec", "end"}
)
_CAPTURE = {
    "package",
    "pin",
    "diff pin",
    "model",
    "model selector",
    "algorithmic model",
    "voltage range",
    "ibis ver",
    "file name",
    "file rev",
    "date",
    "component",
    "end",
}


class Rejected(ValueError):
    def __init__(self, code, line=0):
        self.issue = dict(code=code, line=line, detail="")
        super().__init__(code)


def _need(ok, code, line=0):
    if not ok:
        raise Rejected(code, line)


def _real(text, unit):
    if text.lower() == "na":
        return None
    match = _NUMBER.fullmatch(text) if len(text) <= 32 else None
    _need(match, "NUMBER")
    data, tail = match.groups()
    factor = 1.0
    if tail not in ("", unit):
        _need(tail[0] in _SCALE and tail[1:] in ("", unit) and "e" not in data.lower(), "UNIT")
        factor = _SCALE[tail[0]]
    value = float(data) * factor
    nonzero = re.search("[1-9]", data.lower().partition("e")[0])
    _need(math.isfinite(value) and (value != 0 or not nonzero), "NUMBER_RANGE")
    return value


def _chunks(raw):
    _need(type(raw) is bytes and 0 < len(raw) <= LIMIT, "FILE_SIZE")
    _need(raw.count(b"\n") <= 200000, "LINE_LIMIT")
    data = raw.replace(b"\r\n", b"\n")
    _need(not re.search(rb"[^\x09\x0a\x20-\x7e]", data), "TEXT_ASCII")
    blocks = []
    comment = "|"
    closing = None
    for ln, line in enumerate(data.decode("ascii").split("\n"), 1):
        _need(len(line) <= 1024, "LINE_SIZE", ln)
        if closing and _COMMENT.fullmatch(line):
            raise Rejected("BLOCK_COMMENT_CHANGE", ln)
        if closing is None:
            hit = _COMMENT.fullmatch(line)
            if hit:
                trailing = hit[2].strip()
                _need(
                    blocks
                    and blocks[-1][0] != "end"
                    and hit[1] in ("|", "!", "#", ";", "%", "$", "*", "@")
                    and (not trailing or trailing.startswith(comment)),
                    "COMMENT_CHAR",
                    ln,
                )
                comment = hit[1]
                continue
        text = line.partition(comment)[0].rstrip()
        if not text:
            continue
        if closing:
            hit = _KEY.fullmatch(text)
            if hit and hit[1].lower().replace("_", " ") == closing:
                _need(not hit[2], "END_ARGUMENT", ln)
                closing = None
                continue
            if closing == "end package model" and hit:
                key = hit[1].lower().replace("_", " ")
                _need(
                    key not in ("define package model", "end", "end define package model"),
                    "PACKAGE_BOUNDARY",
                    ln,
                )
            if blocks[-1][0] == "algorithmic model":
                _need(not text.lstrip().startswith("["), "AMI_BOUNDARY", ln)
                blocks[-1][3].append((ln, text.strip()))
            continue
        _need(not blocks or blocks[-1][0] != "end", "AFTER_END", ln)
        if text.lstrip().startswith("["):
            hit = _KEY.fullmatch(text)
            _need(hit, "KEYWORD", ln)
            key = hit[1].lower().replace("_", " ")
            _need(len(blocks) < 32768, "SECTION_LIMIT", ln)
            blocks.append((key, hit[2] or "", ln, []))
            if key not in _KNOWN:
                # Its grammar and closing marker are unknown. Never scan through it.
                return blocks, ln
            if key in _SPECIAL_BLOCK:
                closing = "end package model" if key == "define package model" else "end " + key
        else:
            _need(blocks, "UNATTACHED_TEXT", ln)
            if blocks[-1][0] in _CAPTURE:
                blocks[-1][3].append((ln, text.strip()))
    _need(closing is None, "BLOCK_UNCLOSED")
    _need(blocks and blocks[-1][0] == "end" and not blocks[-1][1], "END_REQUIRED")
    return blocks, 0


def _item(line, **kwargs):
    return dict(line=line, issues=[], blocked=False, **kwargs)


def _issue(db, item, code, line, *, warning=False):
    _need(len(db["diagnostics"]) < 4096, "DIAGNOSTIC_LIMIT", line)
    db["diagnostics"].append(
        dict(code=code, line=line, severity="warning" if warning else "blocked")
    )
    if code not in item["issues"]:
        item["issues"].append(code)
    if not warning:
        item["blocked"] = True


def _location(db, c, rows):
    for line, text in rows:
        match = re.fullmatch(r"(si_location|timing_location)(?:\s*=\s*|\s+)(pin|die)", text, re.I)
        if not match or match[1].lower() in c["locations"]:
            _issue(db, c, "COMPONENT_TEXT", line)
        else:
            c["locations"][match[1].lower()] = match[2].lower()
            _issue(db, c, "LOCATION_DECLARED_ONLY", line, warning=True)


def rlc_value(token, column):
    """Parse one passive declaration in SI. Missing values stay distinct from zero."""
    if column == "r_pin":
        # Keep the scale prefix case-sensitive, including M vs m.
        token = re.sub(r"(?:Ohms?|ohms)$", "ohm", token)
    return _real(token, {"r_pin": "ohm", "l_pin": "H", "c_pin": "F"}[column])


def _field_ok(token, column):
    if len(token) > 24:
        return False
    try:
        rlc_value(token, column)
        return True
    except Rejected:
        return False


def _pins(db, c, header, rows, ln):
    cols = header.lower().split()
    if cols[:2] != ["signal_name", "model_name"] or sorted(cols[2:]) not in (
        [],
        ["c_pin", "l_pin", "r_pin"],
    ):
        _issue(db, c, "PIN_HEADER", ln)
        return
    for line, text in rows:
        fields = text.split()
        extended = "_" in fields[0] or any(len(t) > 9 for t in fields[3:])
        if (
            len(fields) not in (3, 6)
            or len(fields) > len(cols) + 1
            or not _PIN.fullmatch(fields[0])
            or not all(_NAME.fullmatch(v) for v in fields[1:3])
            or (extended and any(not _field_ok(t, h) for t, h in zip(fields[3:], cols[2:])))
        ):
            _issue(db, c, "PIN_ROW", line)
            continue
        key, signal, ref = fields[:3]
        pins = c["pins"]
        if key in pins:
            _issue(db, pins[key], "DUPLICATE_PIN", line)
            continue
        _need(len(pins) < 32768, "PIN_LIMIT", line)
        role = ref.upper() if ref.lower() in _SPECIAL else "SIGNAL"
        pins[key] = _item(
            line,
            pin=key,
            signal=signal,
            ref=ref,
            role=role,
            rlc_columns_only=len(fields) == 6,
            rlc_fields=dict(zip(cols[2:], fields[3:])),
            pair_role=None,
            mate=None,
        )
        if "_" in key:
            _issue(db, pins[key], "PIN_ID_EXTENSION", line, warning=True)
        if any(len(t) > 9 for t in fields[3:]):
            _issue(db, pins[key], "RLC_WIDTH_EXTENSION", line, warning=True)
        if role in ("POWER", "GND"):
            c["rails"].append(key)


def _pairs(db, c, header, rows, ln):
    cols = header.lower().split()
    if cols[:3] != ["inv_pin", "vdiff", "tdelay_typ"] or cols[3:] not in (
        [],
        ["tdelay_min", "tdelay_max"],
    ):
        _issue(db, c, "DIFF_HEADER", ln)
        return
    if not rows or not c["pins"]:
        _issue(db, c, "DIFF_BEFORE_PINS_OR_EMPTY", ln)
    for line, text in rows:
        f = text.split()
        if (
            len(f) not in (4, 6)
            or len(f) > len(cols) + 1
            or not all(_PIN.fullmatch(p) for p in f[:2])
            or any(len(v) > 9 for v in f[2:])
        ):
            _issue(db, c, "DIFF_ROW", line)
            continue
        p, n = f[:2]
        pair = _item(line, p=p, n=n, source="Diff Pin", vdiff_raw_V=None, delay_raw_s=None)
        c["pairs"].append(pair)
        if "_" in p or "_" in n:
            _issue(db, pair, "PAIR_ID_EXTENSION", line, warning=True)
        try:
            pair["vdiff_raw_V"] = _real(f[2], "V")
            pair["delay_raw_s"] = dict(
                zip(("typ", "min", "max"), [_real(t, "s") for t in f[3:] + ["NA"] * (6 - len(f))])
            )
        except Rejected:
            _issue(db, pair, "DIFF_NUMBER", line)
        if p == n:
            _issue(db, pair, "PAIR_SELF", line)
        for key, mate, role in ((p, n, "P"), (n, p, "N")):
            pin = c["pins"].get(key)
            if pin is None:
                _issue(db, pair, "PAIR_PIN_UNDEFINED", line)
                continue
            if pin["role"] != "SIGNAL":
                _issue(db, pair, "PAIR_NON_SIGNAL", line)
            if pin["mate"] is not None:
                code = "PAIR_REUSE"
                if pin["mate"] == mate:
                    code = (
                        "PAIR_DUPLICATE"
                        if pin["pair_role"] == role
                        else "PAIR_REVERSED_DECLARATION"
                    )
                _issue(db, pin, code, line)
                _issue(db, pair, code, line)
                continue
            pin.update(pair_role=role, mate=mate)
            if pin["signal"].upper().endswith("_N" if role == "P" else "_P"):
                _issue(db, pair, "SUFFIX_DISAGREES", line, warning=True)


def _selector(db, name, items, line):
    sel = _item(line, name=name, options=[], declared_default=None)
    found = set()
    for n, text in items:
        row = text.split(maxsplit=1)
        if len(row) != 2 or not _NAME.fullmatch(row[0]):
            _issue(db, sel, "SELECTOR_ROW", n)
            continue
        key, description = row
        if key in found:
            _issue(db, sel, "SELECTOR_DUPLICATE", n)
            continue
        _need(len(found) < 1024, "SELECTOR_LIMIT", n)
        found.add(key)
        sel["options"].append(
            dict(
                model=key, line=n, description=description[:128], truncated=len(description) > 128
            )
        )
    if sel["options"]:
        sel["declared_default"] = sel["options"][0]["model"]
    else:
        _issue(db, sel, "SELECTOR_EMPTY", line)
    return sel


def _model(db, name, rows, ln):
    model = _item(
        ln,
        name=name,
        model_type=None,
        directions=[],
        polarity=None,
        supply_V=None,
        ami_declared=False,
        ami_entries=[],
        analog_sections={},
    )
    seen = set()
    for line, text in rows:
        parts = re.split(r"\s*=\s*|\s+", text, maxsplit=1)
        key = parts[0].lower()
        if key in ("executable", "executable_tx", "executable_rx"):
            _issue(db, model, "EXECUTABLE_OUTSIDE_BLOCK", line)
        if key not in ("model_type", "polarity"):
            continue
        if key in seen or len(parts) != 2:
            _issue(db, model, "MODEL_FIELD_DUPLICATE_OR_EMPTY", line)
            continue
        seen.add(key)
        if key == "model_type":
            canonical = _TYPE_NAME.get(parts[1].lower())
            if not canonical:
                _issue(db, model, "MODEL_TYPE_UNSUPPORTED", line)
                continue
            model.update(model_type=canonical, directions=list(_TYPES[canonical]))
        elif parts[1].lower() in ("inverting", "non-inverting"):
            model["polarity"] = parts[1].lower()
        else:
            _issue(db, model, "POLARITY_UNRECOGNIZED", line, warning=True)
    if "model_type" not in seen:
        _issue(db, model, "MODEL_TYPE_MISSING", ln)
    return model


def _ami(db, m, arg, rows, line):
    if m["ami_declared"]:
        _issue(db, m, "AMI_DUPLICATE", line)
        return
    m["ami_declared"] = True
    _issue(db, m, "AMI_DECLARATION_ONLY", line, warning=True)
    if db["version"].startswith("4.") or not rows or arg:
        _issue(db, m, "AMI_CONTEXT", line)
    directions = m["directions"]
    seen = set()
    for ln, text in rows:
        parts = text.split()
        if len(parts) != 4 or len(parts[1]) > 100 or not _PLATFORM.fullmatch(parts[1]):
            _issue(db, m, "AMI_ROW", ln)
            continue
        key, platform, _, _ = parts
        key = key.lower()
        direction = None
        if key == "executable" and len(directions) == 1:
            direction = directions[0]
        elif len(directions) == 2 and key in ("executable_rx", "executable_tx"):
            direction = "Rx" if key.endswith("rx") else "Tx"
        if not direction:
            _issue(db, m, "AMI_DIRECTION", ln)
            continue
        tag = direction, platform.lower()
        if tag in seen:
            _issue(db, m, "AMI_DUPLICATE_PLATFORM", ln)
            continue
        seen.add(tag)
        # Never retain, open, resolve or hand off the two file arguments.
        m["ami_entries"].append(dict(direction=direction, platform=platform, line=ln))


def _supply(db, m, arg, rows, line):
    fields = arg.split()
    if m["analog_sections"]["voltage range"] != 1 or len(fields) != 3 or rows:
        m["supply_V"] = None
        _issue(db, m, "VOLTAGE_RANGE_AMBIGUOUS", line, warning=True)
        return
    try:
        values = [_real(v, "V") for v in fields]
        _need(values[0] is not None, "MISSING_TYP")
    except Rejected:
        _issue(db, m, "VOLTAGE_RANGE_UNREADABLE", line, warning=True)
        return
    m["supply_V"] = dict(zip(("typ", "min", "max"), values))


def _resolve(db):
    models, sels = db["models"], db["selectors"]
    for name, sel in sels.items():
        for opt in sel["options"]:
            target = opt["model"]
            if target not in models or target in sels:
                _issue(db, sel, "SELECTOR_UNDEFINED_OR_NESTED", opt["line"])
            elif models[target]["model_type"] in ("Series", "Series_switch"):
                _issue(db, sel, "SERIES_SELECTOR", opt["line"])
    for m in models.values():
        m["supply_status"] = (
            "declared"
            if m["supply_V"] is not None
            else "ambiguous"
            if "voltage range" in m["analog_sections"]
            else "absent"
        )
    for c in db["components"].values():
        if not c["pins"]:
            _issue(db, c, "PINS_MISSING", c["line"])
        nets = {}
        for pin in c["pins"].values():
            nets.setdefault(pin["signal"], set()).add(pin["role"])
        for pin in c["pins"].values():
            roles = nets[pin["signal"]]
            if roles & {"POWER", "GND"} and len(roles) > 1:
                _issue(db, pin, "RAIL_CONFLICT", pin["line"])
            if pin["role"] != "SIGNAL":
                continue
            ref = pin["ref"]
            if ref not in models and ref not in sels:
                _issue(db, pin, "PIN_UNDEFINED", pin["line"])
            elif ref in models and models[ref]["model_type"] in ("Series", "Series_switch"):
                _issue(db, pin, "SERIES_PIN", pin["line"])
            elif (models.get(ref) or sels.get(ref))["blocked"]:
                _issue(db, pin, "REFERENCE_BLOCKED", pin["line"])
        for pair in c["pairs"]:
            p, n = c["pins"].get(pair["p"]), c["pins"].get(pair["n"])
            if not p or not n:
                continue
            if p["blocked"] or n["blocked"]:
                _issue(db, pair, "PAIR_PIN_BLOCKED", pair["line"])
            if p["ref"] != n["ref"]:
                _issue(db, pair, "DISTINCT_REFERENCES", pair["line"], warning=True)
            if p["signal"] == n["signal"]:
                _issue(db, pair, "IDENTICAL_SIGNAL_NAMES", pair["line"], warning=True)
        c["single_ended"] = [
            k
            for k, p in c["pins"].items()
            if p["role"] == "SIGNAL"
            and not p["mate"]
            and not p["blocked"]
            and not c["blocked"]
            and not db["blocked"]
        ]


def browse(raw, filename):
    """Inventory an explicitly chosen byte string. No file or model is opened."""
    _need(
        type(filename) is str
        and len(filename) <= 64
        and re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]{0,59}\.ibs", filename, re.I | re.ASCII)
        and ".." not in filename
        and not re.fullmatch(r"(con|prn|aux|nul|com[0-9]|lpt[0-9])", filename.split(".")[0], re.I),
        "BASENAME",
    )
    chunks, cut = _chunks(raw)
    # Keep source offsets. Permit just this one date placement in the
    # metadata view, and only if the required fields remain unambiguous.
    date_line = None
    if [x[0] for x in chunks[:4]] == ["ibis ver", "file name", "date", "file rev"]:
        _, stamp, date_line, rows = chunks[2]
        _need(
            stamp and not rows and sum(x[0] == "date" for x in chunks) == 1,
            "DATE_AMBIGUOUS",
            date_line,
        )
        chunks[2], chunks[3] = chunks[3], chunks[2]
    _need([r[0] for r in chunks[:3]] == ["ibis ver", "file name", "file rev"], "HEADER")
    _need(all(arg and not rows for _, arg, _, rows in chunks[:3]), "HEADER_TEXT")
    _need(chunks[0][1] in VERSIONS, "VERSION", chunks[0][2])
    db = dict(
        schema=SCHEMA,
        status="inventory",
        filename=filename,
        sha256=sha256(raw).hexdigest(),
        version=chunks[0][1],
        revision=chunks[2][1][:128],
        components={},
        models={},
        selectors={},
        simulation=False,
        execution_allowed=False,
        strict_validation=False,
        issues=[],
        blocked=False,
        diagnostics=[],
        opaque_blocks=[],
        stopped_at=cut or None,
    )
    if date_line:
        _issue(db, db, "DATE_BEFORE_REV", date_line, warning=True)
    if chunks[1][1] != filename:
        _issue(db, db, "NAME_MISMATCH", chunks[1][2])
    if cut:
        _issue(db, db, "UNKNOWN_SECTION_STOP", cut)
    active, stage = None, None
    for key, arg, line, rows in chunks[3:]:
        if key == "end" or line == cut:
            break
        if key in _HEADER:
            _need(
                key not in ("ibis ver", "file name", "file rev") and stage is None,
                "HEADER_ORDER",
                line,
            )
        elif key in ("component", "model selector", "model"):
            eligible = (
                _COMPONENT_LABEL.fullmatch(arg)
                if key == "component"
                else _NAME.fullmatch(arg) and arg.lower() not in _SPECIAL | {"na"}
            )
            _need(eligible, "DECLARATION_NAME", line)
            table = db[
                {"component": "components", "model selector": "selectors", "model": "models"}[key]
            ]
            _need(len(table) < (512 if key == "component" else 4096), "DECLARATION_LIMIT", line)
            stage = key
            if arg in table:
                _issue(db, table[arg], "DUPLICATE_DECLARATION", line)
                active = None
                continue
            if key == "component":
                active = _item(
                    line,
                    name=arg,
                    pins={},
                    pairs=[],
                    rails=[],
                    mapping_declared=False,
                    sections=[],
                    locations={},
                    rlc_defaults=[],
                )
                _location(db, active, rows)
            elif key == "model":
                active = _model(db, arg, rows, line)
            else:
                active = _selector(db, arg, rows, line)
            table[arg] = active
            if key != "component" and arg in db["models"] and arg in db["selectors"]:
                for owner in (db["models"][arg], db["selectors"][arg]):
                    _issue(db, owner, "AMBIGUOUS_REFERENCE", line)
        elif key in _COMPONENT:
            _need(stage == "component", "COMPONENT_SCOPE", line)
            if active is None:
                continue
            if key in active["sections"] and key in ("pin", "diff pin"):
                _issue(db, active, "DUPLICATE_PIN_SECTION", line)
                continue
            active["sections"].append(key)
            if key == "pin":
                _pins(db, active, arg, rows, line)
            elif key == "diff pin":
                _pairs(db, active, arg, rows, line)
            elif key == "package":
                active["rlc_defaults"].append((arg, line, rows))
            elif key == "pin mapping":
                active["mapping_declared"] = True
                _issue(db, active, "PIN_MAPPING_UNINTERPRETED", line, warning=True)
        elif key == "submodel":
            stage, active = "submodel", None
            _issue(db, db, "SUBMODEL_UNINTERPRETED", line, warning=True)
        elif key in _OPAQUE:
            db["opaque_blocks"].append(dict(section=key, line=line))
            _issue(db, db, "OPAQUE_SECTION", line, warning=True)
        elif key == "algorithmic model":
            _need(stage == "model", "AMI_SCOPE", line)
            if active is not None:
                _ami(db, active, arg, rows, line)
        elif key in _ANALOG or key == "submodel spec":
            _need(stage in ("model", "submodel"), "MODEL_SCOPE", line)
            if active is not None:
                counts = active["analog_sections"]
                counts[key] = counts.get(key, 0) + 1
                if key in ("rgnd", "rpower"):
                    _issue(db, active, "PASSIVE_SECTION_UNINTERPRETED", line, warning=True)
                if key == "voltage range":
                    _supply(db, active, arg, rows, line)
    if not db["components"]:
        _issue(db, db, "NO_COMPONENT", 0)
    _resolve(db)
    if any(d["severity"] == "blocked" for d in db["diagnostics"]):
        db["status"] = "partial"
    return db


def _matched(db, component, pin, choice):
    ref = pin["ref"]
    _need(pin["role"] == "SIGNAL", "NON_SIGNAL", pin["line"])
    _need(not pin["blocked"], "PIN_BLOCKED", pin["line"])
    selector = db["selectors"].get(ref)
    options = [opt["model"] for opt in selector["options"]] if selector else [ref]
    if choice is None:
        _need(len(options) == 1, "MODEL_CHOICE", pin["line"])
        choice = options[0]
    _need(type(choice) is str and choice in options, "MODEL_UNAVAILABLE", pin["line"])
    model = db["models"][choice]
    _need(not model["blocked"] and model["directions"], "MODEL_BLOCKED", model["line"])
    linked = [k for k, v in component["pins"].items() if v["ref"] == ref] if selector else []
    return dict(
        pin=pin["pin"],
        signal=pin["signal"],
        ref=ref,
        options=options,
        pin_issues=pin["issues"],
        selector=ref if selector else None,
        linked_pins=linked,
        declared_default=options[0] if selector else None,
        model=choice,
        model_type=model["model_type"],
        directions=model["directions"],
        supply_V=model["supply_V"],
        supply_status=model["supply_status"],
        ami_declared=model["ami_declared"],
        ami_entries=model["ami_entries"],
        model_issues=model["issues"],
    )


def select(raw, filename, *, expected_sha256, component, p, n=None, model=None, model_n=None):
    """Reparse the original bytes. The returned selection contains metadata only."""
    db = browse(raw, filename)
    _need(type(expected_sha256) is str and expected_sha256 == db["sha256"], "STALE_SOURCE")
    _need(not db["blocked"], "INVENTORY_BLOCKED")
    _need(type(component) is str and component in db["components"], "COMPONENT_CHOICE")
    c = db["components"][component]
    _need(not c["blocked"], "COMPONENT_BLOCKED", c["line"])
    pins = c["pins"]
    _need(type(p) is str and p in pins, "PIN_CHOICE")
    pair = None
    if n is not None:
        _need(type(n) is str and p != n and n in pins, "PAIR_CHOICE")
        pairs = {(z["p"], z["n"]): z for z in c["pairs"]}
        _need(not ((p, n) in pairs and (n, p) in pairs), "PAIR_CONFLICT")
        _need((n, p) not in pairs, "PAIR_REVERSED")
        _need((p, n) in pairs, "PAIR_UNKNOWN")
        pair = pairs[(p, n)]
        _need(not pair["blocked"], "PAIR_BLOCKED", pair["line"])
    else:
        _need(not pins[p]["mate"], "DIFF_MATE_REQUIRED", pins[p]["line"])
        _need(model_n is None, "SINGLE_MODEL_ONLY")
    left = _matched(db, c, pins[p], model)
    legs = {"P" if pair else "single": left}
    directions = left["directions"]
    if pair:
        if pins[p]["ref"] == pins[n]["ref"]:
            _need(
                model_n is None or model_n == left["model"], "SHARED_MODEL_CONFLICT", pair["line"]
            )
            model_n = left["model"]
        right = _matched(db, c, pins[n], model_n)
        legs["N"] = right
        directions = [d for d in directions if d in right["directions"]]
        _need(directions, "DIRECTION_MISMATCH", pair["line"])
    return dict(
        schema=SCHEMA,
        filename=filename,
        sha256=db["sha256"],
        version=db["version"],
        component=component,
        status="selected_metadata",
        pair=pair,
        legs=legs,
        directions=directions,
        polarity_source="Diff Pin" if pair else None,
        simulation=False,
        execution_allowed=False,
        strict_validation=False,
        component_issues=c["issues"],
        locations=c["locations"],
        file_issues=db["issues"],
        inventory_status=db["status"],
        diagnostic_count=len(db["diagnostics"]),
    )
