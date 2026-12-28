"""Static, local IBIS-AMI companion inspection. No library loader or model execution."""

from hashlib import sha256
import math
import os
from pathlib import Path
import re
import stat

SCHEMA = "ibis.ami.static/1"
_LIMIT = 1 << 20
_DEVICE = re.compile(r"(?:con|prn|aux|nul|clock\$|conin\$|conout\$|(?:com|lpt)[0-9¹²³])", re.I)


class Rejected(ValueError):
    """Only a stable, input-independent issue code and source line."""

    def __init__(self, code, line=0):
        self.issue = {"code": code, "line": line, "detail": ""}
        super().__init__(code)


def _need(condition, code, line=0):
    if not condition:
        raise Rejected(code, line)


def _text(raw):
    _need(type(raw) is bytes and 0 < len(raw) <= _LIMIT, "FILE_SIZE")
    data = raw.replace(b"\r\n", b"\n")
    _need(not re.search(rb"[^\x09\x0a\x20-\x7e]", data), "TEXT_ASCII")
    return data.decode("ascii")


def _reserved(segment):
    return _DEVICE.fullmatch(segment.partition(".")[0].rstrip()) is not None


_TOKEN = re.compile(r'[ \t]+|\|.*|[()]|"[^"\n|]*"|[^ \t()\n"|]+')
_NAME = re.compile(r"[A-Za-z0-9_+-][A-Za-z0-9_.+-]{0,63}")
_FLOAT = re.compile(r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?")
_INTEGER = re.compile(r"([+-]?\d+)(?:[eE]\+?(\d+))?")
_RESERVED = {
    "AMI_Version": "String",
    "Init_Returns_Impulse": "Boolean",
    "GetWave_Exists": "Boolean",
    "Ignore_Bits": "Integer",
    "Modulation": "String",
    "PAM4_Mapping": "String",
    "PAM4_UpperThreshold": "Float",
    "PAM4_CenterThreshold": "Float",
    "PAM4_LowerThreshold": "Float",
}
_TYPES = {"Boolean", "String", "Float", "Integer", "Tap", "UI"}
_FORMATS = {"Value", "Range", "List"}


class _Node:
    def __init__(self, line):
        self.line = line
        self.name = None
        self.children = {}
        self.atoms = []


def _tree(raw):
    root, stack, count = None, [], 0
    for line, text in enumerate(_text(raw).split("\n"), 1):
        pos, last_atom = 0, False
        while pos < len(text):
            hit = _TOKEN.match(text, pos)
            _need(hit, "TOKEN", line)
            pos = hit.end()
            token = hit[0]
            if token[0] in " \t|":
                last_atom = False
                continue
            count += 1
            _need(count <= 65536 and len(token) <= 4096, "TOKEN_LIMIT", line)
            if token == "(":
                _need(len(stack) < 24, "TREE_DEPTH", line)
                if stack:
                    _need(stack[-1].name and not stack[-1].atoms, "TREE_MIX", line)
                else:
                    _need(root is None, "TREE_ROOT", line)
                stack.append(_Node(line))
            elif token == ")":
                _need(stack and stack[-1].name, "TREE_CLOSE", line)
                node = stack.pop()
                _need(node.atoms or node.children, "EMPTY_NODE", node.line)
                if stack:
                    children = stack[-1].children
                    _need(node.name not in children, "DUPLICATE_NAME", node.line)
                    children[node.name] = node
                else:
                    root = node
            else:
                _need(stack and not last_atom, "TREE_ATOM", line)
                node = stack[-1]
                if node.name is None:
                    _need(_NAME.fullmatch(token), "TREE_NAME", line)
                    node.name = token
                else:
                    _need(not node.children, "TREE_MIX", line)
                    node.atoms.append(token)
                last_atom = True
                continue
            last_atom = False
    _need(root is not None and not stack, "TREE_INCOMPLETE")
    return root


def _one(node):
    _need(len(node.atoms) == 1, "SINGLE_VALUE", node.line)
    return node.atoms[0]


def _value(token, kind, line):
    if kind == "String":
        _need(token.startswith('"') and token.endswith('"'), "STRING", line)
        return token[1:-1]
    if kind == "Boolean":
        _need(token in ("True", "False"), "BOOLEAN", line)
        return token == "True"
    _need(len(token) <= 48, "NUMBER_SIZE", line)
    if kind == "Integer":
        hit = _INTEGER.fullmatch(token)
        _need(hit, "INTEGER", line)
        exp = int(hit[2] or 0)
        _need(hit[2] is None or 1 <= exp <= 9, "INTEGER_EXPONENT", line)
        value = int(hit[1]) * 10**exp
        _need(-(2**31) <= value < 2**31, "INTEGER_RANGE", line)
        return value
    _need(_FLOAT.fullmatch(token), "NUMBER", line)
    value = float(token)
    nonzero = re.search("[1-9]", token.lower().partition("e")[0])
    _need(math.isfinite(value) and (value != 0 or not nonzero), "NUMBER_RANGE", line)
    return value


def _children(node):
    _need(node.children, "BRANCH_REQUIRED", node.line)
    items = dict(node.children)
    if "Description" in items:
        d = items.pop("Description")
        _value(_one(d), "String", d.line)
    _need(items, "EMPTY_BRANCH", node.line)
    return items


def _parameter(node):
    parts = _children(node)
    _need("Type" in parts and "Usage" in parts, "PARAMETER_LEAVES", node.line)
    kind, usage = _one(parts.pop("Type")), _one(parts.pop("Usage"))
    _need(kind in _TYPES and usage in {"In", "InOut", "Info", "Out"}, "TYPE_OR_USAGE", node.line)
    tips = parts.pop("List_Tip", None)
    default = parts.pop("Default", None)
    _need(not tips or parts, "LIST_TIP_WITHOUT_LIST", node.line)
    _need(not default or usage != "Out", "OUT_DEFAULT", node.line)
    if not parts:
        _need(default, "PARAMETER_VALUE", node.line)
        values = [_value(_one(default), kind, default.line)]
        return dict(usage=usage, type=kind, format="Default", values=values, default=values[0])
    _need(len(parts) == 1, "FORMAT_CONFLICT", node.line)
    key, leaf = next(iter(parts.items()))
    tokens = leaf.atoms
    if key == "Format":
        _need(tokens, "FORMAT", leaf.line)
        key, tokens = tokens[0], tokens[1:]
    _need(key in _FORMATS and 1 <= len(tokens) <= 256, "FORMAT", leaf.line)
    values = [_value(token, kind, leaf.line) for token in tokens]
    choice = _value(_one(default), kind, default.line) if default else values[0]
    if key == "Value":
        _need(len(values) == 1 and not default, "VALUE_DEFAULT", leaf.line)
    if key == "Range":
        _need(
            kind in {"Integer", "Float", "Tap", "UI"} and len(values) == 3, "RANGE_TYPE", leaf.line
        )
        typ, low, high = values
        _need(low <= typ <= high and low <= choice <= high, "RANGE_BOUNDS", leaf.line)
    if key == "List":
        _need(choice in values, "LIST_DEFAULT", leaf.line)
    record = dict(
        usage=usage,
        type=kind,
        format=key,
        values=values,
        default=choice if usage != "Out" else None,
    )
    if tips is not None:
        _need(key == "List", "LIST_TIP_WITHOUT_LIST", tips.line)
        _need(len(tips.atoms) == len(values), "LIST_TIP_SIZE", tips.line)
        labels = [_value(token, "String", tips.line) for token in tips.atoms]
        _need(all(labels), "LIST_TIP_EMPTY", tips.line)
        direct, inverse = {}, {}
        for value, label in zip(values, labels):
            _need(
                direct.setdefault(value, label) == label
                and inverse.setdefault(label, value) == value,
                "LIST_TIP_CONFLICT",
                tips.line,
            )
        record["list_tips"] = labels
    return record


def _specific(node, path, rows):
    parts = _children(node)
    if any(item.atoms for item in parts.values()):
        _need(path and node.name not in _RESERVED, "SPECIFIC_PARAMETER", node.line)
        rows.append(dict(path=path, line=node.line, **_parameter(node)))
        return
    for item in parts.values():
        _need(
            item.name not in _RESERVED
            and item.name
            not in _TYPES
            | _FORMATS
            | {
                "Type",
                "Usage",
                "Format",
                "Default",
                "List_Tip",
                "In",
                "InOut",
                "Out",
                "Info",
                "Dep",
                "Reserved_Parameters",
                "Model_Specific",
            },
            "RESERVED_NAME",
            item.line,
        )
        _specific(item, path + [item.name], rows)


def parse_ami(raw, *, direction=None):
    """Parse a narrow case-sensitive parameter subset. Never resolve value strings as files."""
    root = _tree(raw)
    sections = _children(root)
    _need(
        list(sections) in (["Reserved_Parameters"], ["Reserved_Parameters", "Model_Specific"]),
        "RESERVED_ORDER",
        root.line,
    )
    reserved = _children(sections["Reserved_Parameters"])
    _need(next(iter(reserved)) == "AMI_Version", "VERSION_FIRST")
    _need({"Init_Returns_Impulse", "GetWave_Exists"} <= set(reserved), "RESERVED_MISSING")
    _need(direction in (None, "Rx", "Tx"), "DIRECTION_CHOICE")
    claims, descriptors = {}, {}
    for name, node in reserved.items():
        _need(name in _RESERVED, "RESERVED_UNSUPPORTED", node.line)
        p = _parameter(node)
        selectable = name in ("Modulation", "PAM4_Mapping")
        _need(
            (p["usage"] == "Info" or selectable and p["usage"] == "In")
            and p["type"] == _RESERVED[name]
            and (p["format"] in ("Value", "Default") or selectable and p["format"] == "List"),
            "RESERVED_DESCRIPTOR",
            node.line,
        )
        claims[name] = p["default"]
        descriptors[name] = p
    _need(claims["AMI_Version"] in ("7.1", "7.2"), "AMI_VERSION")
    _need(claims["Init_Returns_Impulse"] or claims["GetWave_Exists"], "NO_SIGNAL_PATH")
    _need(claims.get("Ignore_Bits", 0) >= 0, "IGNORE_BITS")
    modes = descriptors["Modulation"]["values"] if "Modulation" in descriptors else ["NRZ"]
    _need(set(modes) <= {"NRZ", "PAM4"}, "MODULATION")
    if "PAM4_Mapping" in descriptors:
        _need(
            all(sorted(v) == list("0123") for v in descriptors["PAM4_Mapping"]["values"]),
            "PAM4_MAPPING",
        )
    names = ("PAM4_LowerThreshold", "PAM4_CenterThreshold", "PAM4_UpperThreshold")
    _need(direction != "Tx" or not set(names).intersection(claims), "RX_ONLY_PARAMETER")
    if direction == "Rx" and "PAM4" in modes:
        _need(names[0] in claims and names[2] in claims, "RX_THRESHOLDS_REQUIRED")
        _need(
            claims[names[0]] < claims.get(names[1], 0.0) < claims[names[2]], "RX_THRESHOLD_ORDER"
        )
    default_mode = claims.get("Modulation", "NRZ")
    mapping = claims.get("PAM4_Mapping", "0132") if default_mode == "PAM4" else None
    rows = []
    if "Model_Specific" in sections:
        _specific(sections["Model_Specific"], [], rows)
    return dict(
        schema=SCHEMA,
        sha256=sha256(raw).hexdigest(),
        root=root.name,
        status="parameters",
        direction_checked=direction,
        reserved=claims,
        descriptors=descriptors,
        model_specific=rows,
        modulation_default=default_mode,
        pam4_default_mapping=mapping,
        ignore_ui=claims.get("Ignore_Bits", 0),
        simulation=False,
        execution_allowed=False,
    )


def _root(value):
    _need(type(value) in (str, type(Path())), "ROOT")
    text = str(value)
    _need(0 < len(text) <= 4096 and not any(ord(c) < 32 for c in text), "ROOT")
    if os.name == "nt":
        text = text.replace("/", "\\")
        _need(re.match(r"^[A-Za-z]:\\", text) and ":" not in text[2:], "LOCAL_ROOT")
    else:
        _need(
            text.startswith("/")
            and not text.startswith("//")
            and "\\" not in text
            and ":" not in text,
            "LOCAL_ROOT",
        )
    parts = text.split(os.sep)
    _need(
        len(parts) <= 96 and all(not (p.endswith((".", " ")) or _reserved(p)) for p in parts),
        "ROOT",
    )
    root = Path(text)
    _need(root.is_absolute() and root.parent != root, "ROOT")
    return root


def _regular(st):
    _need(
        stat.S_ISREG(st.st_mode)
        and not getattr(st, "st_file_attributes", 0) & 0x400
        and st.st_nlink == 1
        and st.st_ino,
        "FILE_ALIAS",
    )
    stamp = getattr(st, "st_birthtime_ns", None) if os.name == "nt" else st.st_ctime_ns
    return st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, stamp


def _record(path, optional=False):
    parents = []
    try:
        for directory in reversed(path.parents):
            st = directory.lstat()
            _need(
                stat.S_ISDIR(st.st_mode) and not getattr(st, "st_file_attributes", 0) & 0x400,
                "DIRECTORY_ALIAS",
            )
            parents.append((st.st_dev, st.st_ino))
        meta = _regular(path.lstat())
        _need(path.resolve(strict=True) == path, "FILE_RESOLUTION")
        return parents, meta
    except FileNotFoundError:
        if optional:
            return None
    raise Rejected("SOURCE_MISSING")


def _read(path, before):
    _need(path.suffix.lower() in {".ibs", ".ami"}, "TEXT_ONLY")
    length = before[1][2]
    _need(0 < length <= _LIMIT, "FILE_SIZE")
    flags = os.O_RDONLY
    for name in ("O_BINARY", "O_NOFOLLOW", "O_NONBLOCK", "O_CLOEXEC", "O_NOINHERIT"):
        flags |= getattr(os, name, 0)
    fd = os.open(path, flags)
    try:
        _need(_regular(os.fstat(fd)) == before[1] and _record(path) == before, "FILE_CHANGED")
        with os.fdopen(fd, "rb", closefd=False) as f:
            data = f.read(_LIMIT + 1)
        _need(
            len(data) == length
            and _regular(os.fstat(fd)) == before[1]
            and _record(path) == before,
            "FILE_CHANGED",
        )
        return data
    finally:
        os.close(fd)
