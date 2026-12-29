"""Text-only library view. Names inside an IBIS file never become paths to open."""

from pathlib import Path
from hashlib import sha256
from itertools import product
import json
import re
import struct
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent


def _readers():
    """Load the sibling modules even in isolated Python mode."""
    sys.path.insert(0, str(ROOT))
    try:
        import ibis_inventory
        import ami_text
        import package_rlc

        return ibis_inventory, ami_text, package_rlc
    finally:
        sys.path.pop(0)


ib, am, rlc = _readers()
# These are the only bundled text inputs, with immutable file identity.
SAMPLES = {
    "Single I/O": {
        "card": "examples/ibis-si/linear.ibs",
        "sha256": "d8154d55a1a7a075d25beafd3344e8c05cb6820c08925d577d330e5b1c455777",
    },
    "Drive strength": {
        "card": "examples/ibis-si/board.ibs",
        "sha256": "b896cc9c1b5f0fd2762f5138bb0e4976de01c74790429093cd0ef5996c2459ad",
    },
    "Differential Tx": {
        "card": "examples/ibisami/example_tx.ibs",
        "sha256": "909ee7dfebbedbb9378e4114df1ef52c1477ea8579677975bfb727658dae69fb",
        "ami": "examples/ibisami/example_tx.ami",
        "ami_sha256": "856ffadd5fc29e749557f01c544eceb22e786910c7e89b39ec2657233b8dac34",
    },
    "Differential Rx": {
        "card": "examples/ibisami/example_rx.ibs",
        "sha256": "37b7bf1b6c50fe56c4daaad344de1b3cabe7a7f139ca1b76c4058a943f39fbe9",
        "ami": "examples/ibisami/example_rx.ami",
        "ami_sha256": "6d4038a184cb10af355dbd02b9392258d7e2b3bb9b0cddc211349db66ef80c38",
    },
}
VIEWS = ("catalog", "package", "modes", "platforms", "parameters", "issues")
MAX_REQUEST = 1024 * 1024
PAGE = 120


def need(ok, code):
    if not ok:
        raise ib.Rejected(code)


def token(*x):
    return sha256(json.dumps(x, ensure_ascii=True, separators=(",", ":")).encode()).hexdigest()


def fmt(a):
    if a is None:
        return "--"
    if isinstance(a, float):
        return format(a, ".7g")
    if isinstance(a, bool):
        return "Yes" if a else "No"
    if isinstance(a, (tuple, list)):
        return ", ".join(map(fmt, a))[:256]
    return str(a)[:256]


def table(cols, rows):
    return dict(columns=cols, units=[""] * len(cols), rows=[[fmt(v) for v in r] for r in rows])


def warn(resp, t, sev="warning"):
    resp["messages"].append(dict(text=t, severity=sev))


def options(db, pin):
    ref = pin["ref"]
    if ref in db["selectors"]:
        return [o["model"] for o in db["selectors"][ref]["options"]]
    return [ref]


def choices(db, search):
    if db["blocked"]:
        return
    seen = 0
    for cname, c in db["components"].items():
        if c["blocked"]:
            continue
        pairs = [(q["p"], q["n"]) for q in c["pairs"] if not q["blocked"]]
        for pp, nn in pairs + [(i, None) for i in c["single_ended"]]:
            positive_pin = c["pins"].get(pp)
            negative_pin = c["pins"].get(nn) if nn else None
            if (
                not positive_pin
                or positive_pin["blocked"]
                or nn
                and (not negative_pin or negative_pin["blocked"])
            ):
                continue
            both = bool(nn and positive_pin["ref"] == negative_pin["ref"])
            kw = [cname, pp, positive_pin["signal"], positive_pin["ref"]] + (
                [nn, negative_pin["signal"], negative_pin["ref"]] if nn else []
            )
            first = options(db, positive_pin)
            second = options(db, negative_pin) if nn and not both else [None]
            hit = search in " ".join(kw).casefold()
            if not hit:
                if not any(search in m.casefold() for m in first + second if m):
                    continue
            for m1, m2 in product(first, second):
                seen += 1
                need(seen <= 200000, "REFINE_SEARCH")
                if (
                    not hit
                    and search not in m1.casefold()
                    and (not m2 or search not in m2.casefold())
                ):
                    continue
                a = db["models"].get(m1)
                b = db["models"].get(m2) if m2 else a
                if not a or not b or a["blocked"] or b["blocked"]:
                    continue
                dirs = [i for i in a["directions"] if i in b["directions"]]
                if not dirs:
                    continue
                yield (
                    (cname, pp, nn, m1, m2),
                    [
                        cname,
                        pp,
                        positive_pin["signal"],
                        nn,
                        negative_pin["signal"] if negative_pin else None,
                        m1,
                        m2 or (m1 if nn else None),
                        "/".join(dirs),
                    ],
                )


def describe(choice, response):
    v = response["views"]
    selected = []
    roles = []
    for role, x in choice["legs"].items():
        typ = x.get("supply_V") or {}
        roles.append(
            [
                role,
                x["pin"],
                x["signal"],
                x["ref"],
                x["model"],
                x["model_type"],
                x["directions"],
                typ.get("typ"),
                x["declared_default"],
                len(x["linked_pins"]),
            ]
        )
        for ent in x["ami_entries"]:
            if ent["direction"] not in choice["directions"]:
                continue
            e = (x["model"], ent["direction"], ent["platform"])
            if e not in selected:
                selected.append(e)
    need(len(selected) <= 1023, "PLATFORM_LIMIT")
    v["modes"] = table(
        [
            "Leg",
            "Pin",
            "Signal",
            "Reference",
            "Model",
            "Type",
            "Mode",
            "Typ V",
            "First listed",
            "Shared pins",
        ],
        roles,
    )
    return selected


def load_text(path, ext, pin=None):
    need(path.suffix.lower() == ext, "FILE_TYPE")
    before = am._record(path)
    body = am._read(path, before)
    need(pin is None or sha256(body).hexdigest() == pin, "EXAMPLE_CHANGED")
    return body


def card(params):
    f = params.get("file")
    if f:
        p = am._root(f)
        return load_text(p, ".ibs"), p, None
    v = SAMPLES.get(params.get("example", "Differential Rx"))
    need(v is not None, "UNKNOWN_EXAMPLE")
    p = ROOT / v["card"]
    return load_text(p, ".ibs", v["sha256"]), p, v


def clear(i):
    return dict(
        type="reply",
        id=i,
        messages=[],
        views=dict.fromkeys(VIEWS),
        state={},
        pickers={"pick": ["Choose a signal"], "entry": ["Choose a declaration"]},
        enabled=dict(entry=False, readparams=False, pick=False, parameterFile=False),
        readouts=dict(status="Ready", digest="", summary=""),
    )


def require_id(a, b, name):
    need(type(a) is str and a == b, name)


def declaration_rows(b):
    # The inventory already handles inline comments and [Comment Char].
    blocks, cut = ib._chunks(b)
    need(not cut, "ENTRY_BOUNDARY")
    return {
        line: text.split()
        for key, _, _, rows in blocks
        if key == "algorithmic model"
        for line, text in rows
    }


def declaration(rows, slot):
    tokens = rows.get(slot["line"], [])
    need(
        len(tokens) == 4
        and tokens[0].lower() in ("executable", "executable_tx", "executable_rx")
        and tokens[1] == slot["platform"],
        "ENTRY_ID",
    )
    return tokens[2], tokens[3]


def parameter_rows(b, entry):
    root = am._tree(b)
    groups = am._children(root)
    need(
        list(groups) in (["Reserved_Parameters"], ["Reserved_Parameters", "Model_Specific"]),
        "SECTION_ORDER",
    )
    descriptors = am._children(groups["Reserved_Parameters"])
    fields = {k: am._parameter(x) for k, x in descriptors.items()}
    version = fields.get("AMI_Version", {}).get("default")
    need(type(version) is str and len(version) <= 12, "VERSION")
    info = "Metadata only"
    try:
        am.parse_ami(b, direction=entry["direction"])
    except am.Rejected as ex:
        info = "Text only / " + ex.issue["code"]
    values = []
    if "Model_Specific" in groups:
        am._specific(groups["Model_Specific"], [], values)
    need(len(values) + len(fields) <= 512, "PARAMETER_COUNT")

    def one(path, item):
        return [
            path,
            item["type"],
            item["usage"],
            item["format"],
            item["default"],
            item["values"],
            item.get("list_tips", []),
        ]

    rows = [one("Reserved / " + k, v) for k, v in fields.items()]
    rows.extend(one(" / ".join(item["path"]), item) for item in values)
    return (
        table(["Parameter", "Type", "Usage", "Format", "Default", "Values", "Labels"], rows),
        info,
        root.name,
        version,
        len(values),
    )


def clear_parameter(reply, chosen, changed=False):
    # A host "set" updates a widget. It does not confirm a new user choice.
    for key in ("binding", "amiSha256", "parameterReady"):
        reply["state"].pop(key, None)
    reply["views"]["parameters"] = None
    reply["enabled"]["readparams"] = False
    if chosen:
        reply.setdefault("set", {})["parameterFile"] = ""
        if changed:
            reply["readouts"]["status"] = "Parameter text changed"
            warn(
                reply,
                "Contents changed at the selected path. Review the new file before selecting it again.",
            )
        warn(
            reply,
            "Previous parameter selection cleared. With the platform selected, refresh while the field is empty, then choose the file.",
        )
    return reply


def update(req):
    p = req.get("params")
    prev = req.get("state") or {}
    need(type(p) is dict and type(prev) is dict, "REQUEST")
    a = req.get("name", "") if req["type"] == "action" else ""
    need(a in ("", "refresh", "readparams"), "ACTION")
    for k in ("file", "parameterFile", "search", "example"):
        need(p.get(k) is None or type(p[k]) is str, "PARAMETER_TYPE")
    b, path, ex = card(p)
    db = ib.browse(b, path.name)
    statekey = token(db["sha256"], str(path), bool(ex))
    search = (p.get("search") or "").strip().casefold()
    need(len(search) <= 64, "SEARCH")
    idx = p.get("pick", 1)
    platform = p.get("entry", 1)
    page = p.get("page", 1)
    need(
        all(type(j) is int for j in (idx, platform, page))
        and 1 <= idx <= 4096
        and 1 <= platform <= 1024
        and 1 <= page <= 2000,
        "INDEX",
    )
    reply = clear(req["id"])
    out = reply["views"]
    display = reply["readouts"]
    enable = reply["enabled"]
    chosen = p.get("parameterFile")
    if prev.get("source") != token(statekey, search) and page != 1:
        page = 1
        reply.setdefault("set", {})["page"] = 1
    count = 0
    menu = []
    for row in choices(db, search):
        count += 1
        if (page - 1) * PAGE < count <= page * PAGE:
            menu.append(row)
    ticket = token(statekey, page, search, [q[0] for q in menu])
    reply["state"] = dict(source=token(statekey, search), ticket=ticket)
    enable["pick"] = bool(menu)
    display.update(
        status="Blocked inventory"
        if db["blocked"]
        else "Partial inventory"
        if db["status"] == "partial"
        else "Declarations",
        digest=path.name + " / " + db["sha256"][:12] + " / IBIS " + db["version"],
        summary=f"{count} choices, page {page} of {max(1, (count + PAGE - 1) // PAGE)}",
    )
    out["catalog"] = table(
        ["Component", "P / SE", "Signal", "N", "Signal N", "Model", "Model N", "Direction"],
        [q[1] for q in menu],
    )
    visible = (key[:3] for key, _ in menu)
    values = list(rlc.rows(db, visible, ib.rlc_value))
    out["package"] = table(rlc.COLUMNS, values)
    unresolved = sum(row[4] is None for row in values)
    if unresolved:
        display["status"] = "Partial inventory"
        warn(reply, f"{unresolved} unresolved package terms. Check Source in Package RLC.")
    out["issues"] = table(
        ["Line", "Severity", "Reason"],
        [[x["line"], x["severity"], x["code"]] for x in db["diagnostics"][:256]],
    )
    if len(db["diagnostics"]) > 256:
        warn(reply, "Only the first 256 issues are shown.")
    for (c, x, y, m, n), _ in menu:
        reply["pickers"]["pick"].append(
            c + "  " + x + ("+/" + y + "-" if y else "") + "  " + m + (" / " + n if n else "")
        )
    if idx == 1 or prev.get("ticket") != ticket:
        if idx != 1 or platform != 1:
            reply.setdefault("set", {}).update(pick=1, entry=1)
        if a == "readparams":
            warn(reply, "Select the signal and declaration again.")
        return clear_parameter(reply, chosen)
    need(idx <= len(menu) + 1, "STALE_SELECTION")
    c, x, y, m, n = menu[idx - 2][0]
    selected = ib.select(
        b, path.name, expected_sha256=db["sha256"], component=c, p=x, n=y, model=m, model_n=n
    )
    need(not selected["execution_allowed"] and not selected["simulation"], "STATIC_ONLY")
    names = describe(selected, reply)
    slots = []
    rows = declaration_rows(b) if names else {}
    for model, side, host in names:
        (slot,) = [
            v
            for v in db["models"][model]["ami_entries"]
            if (v["platform"], v["direction"]) == (host, side)
        ]
        binary, ami_name = declaration(rows, slot)
        slots.append((model, slot, binary, ami_name))
        reply["pickers"]["entry"].append(model + " / " + side + " / " + host)
    out["platforms"] = table(
        ["Model", "Direction", "Platform", "Library name", "Parameter name"],
        [[s, t["direction"], t["platform"], d, r] for s, t, d, r in slots],
    )
    enable["entry"] = bool(slots)
    more = token(ticket, idx, names)
    reply["state"]["selection"] = more
    display["summary"] = reply["pickers"]["pick"][idx - 1]
    display["status"] = "AMI declared" if slots else "Electrical metadata"
    if platform == 1 or prev.get("selection") != more:
        if platform != 1:
            reply.setdefault("set", {})["entry"] = 1
        if a == "readparams":
            warn(reply, "Choose a platform first.")
        return clear_parameter(reply, chosen)
    need(platform <= len(slots) + 1, "STALE_PLATFORM")
    model, slot, binary, ami_name = slots[platform - 2]
    state = reply["state"]
    if ex is None:
        enable["parameterFile"] = True
        ready = token("parameter", more, platform)
        if not chosen:
            # Never infer an empty choice from a missing field in a stale frame.
            if "parameterFile" in p or a == "refresh":
                state["parameterReady"] = ready
            else:
                warn(reply, "Refresh with the parameter field empty before making a selection.")
            if a == "readparams":
                warn(reply, "Choose a parameter file for this declaration.")
            return reply
        if prev.get("parameterReady") != ready:
            return clear_parameter(reply, chosen)
        state["parameterReady"] = ready
    elif chosen:
        # A retained user path is never a bundled companion.
        reply.setdefault("set", {})["parameterFile"] = ""
    label = token(more, platform, chosen if ex is None else None)
    if ex is None and prev.get("binding") not in (None, label):
        return clear_parameter(reply, chosen)
    state["binding"] = label
    if prev.get("binding") == label and "amiSha256" in prev:
        prior = prev["amiSha256"]
        need(type(prior) is str and re.fullmatch("[a-f0-9]{64}", prior), "PARAMETER_DIGEST")
        state["amiSha256"] = prior
    enable["readparams"] = True
    if a != "readparams":
        return reply
    require_id(prev.get("binding"), label, "STALE_BINDING")
    need(
        re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]{0,94}\.ami", ami_name, re.I), "DECLARED_BASENAME"
    )
    if ex:
        need(ex.get("ami"), "USE_BUNDLED_TEXT")
        q = ROOT / ex["ami"]
        pin = ex["ami_sha256"]
    else:
        q = am._root(chosen)
        pin = None
    need(q.parent == path.parent and q.name == ami_name, "PARAMETER_PAIR")
    ab = load_text(q, ".ami", pin)
    need(load_text(path, ".ibs", db["sha256"]) == b, "SOURCE_CHANGED")
    digest = sha256(ab).hexdigest()
    if ex is None and state.get("amiSha256", digest) != digest:
        return clear_parameter(reply, chosen, changed=True)
    view, status, root, version, size = parameter_rows(ab, slot)
    state["amiSha256"] = digest
    out["parameters"] = view
    display.update(
        status=status,
        summary=f"{root} / AMI {version} / {size} model parameters",
        digest="IBS " + db["sha256"][:12] + " / AMI " + digest[:12],
    )
    if ex is None:
        warn(
            reply, "Only the declared name and folder match. Pairing and direction are unverified."
        )
    warn(reply, "Parameter text only. No executable was opened or loaded.", "info")
    return reply


def respond(req):
    try:
        return update(req)
    except (
        OSError,
        KeyError,
        ValueError,
        TypeError,
        ArithmeticError,
        RecursionError,
        IndexError,
    ) as e:
        r = clear(req["id"])
        r["readouts"]["status"] = "Rejected"
        issue = getattr(e, "issue", {"code": "REQUEST_OR_FILE", "line": 0})
        warn(r, "Review " + issue["code"] + " at line " + str(issue["line"]) + ".", "error")
        r["set"] = dict(pick=1, entry=1, parameterFile="")
        return r


def take(stream, size, *, first=False):
    block = bytearray()
    while len(block) < size:
        chunk = stream.read(size - len(block))
        if not chunk:
            if first and not block:
                return None
            raise ValueError("Short frame")
        block.extend(chunk)
    return block


def send(stream, obj):
    data = json.dumps(obj, allow_nan=False, separators=(",", ":")).encode("utf-8")
    stream.write(struct.pack("<II", len(data), 0) + data)
    stream.flush()


def serve(src, dst):
    def read():
        h = take(src, 8, first=True)
        if h is None:
            return None
        n, extra = struct.unpack("<II", h)
        need(0 < n <= MAX_REQUEST and not extra, "FRAME")
        obj = json.loads(take(src, n).decode("utf-8"))
        need(type(obj) is dict, "OBJECT")
        return obj

    hello = read()
    if (
        not hello
        or hello.get("type") != "hello"
        or type(hello.get("apiVersion")) is not int
        or hello["apiVersion"] < 5
    ):
        return 2
    send(dst, dict(type="hello", apiVersion=5))
    while True:
        msg = read()
        if not msg or msg.get("type") == "bye":
            return 0
        if msg.get("type") == "cancel":
            continue
        if msg.get("type") not in ("action", "update") or type(msg.get("id")) is not int:
            return 2
        send(dst, respond(msg))


if __name__ == "__main__":
    try:
        sys.exit(serve(sys.stdin.buffer, sys.stdout.buffer))
    except (ValueError, OSError, RecursionError):
        sys.exit(2)
