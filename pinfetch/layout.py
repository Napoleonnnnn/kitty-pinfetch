"""Build the text on the right side of the panel.

Three kinds of content:
  preset:NAME        boxes drawn by pinfetch (see PRESETS)
  fastfetch:PATH     your own fastfetch config
  cmd:COMMAND        the output of any command
"""

import os
import re
import subprocess
import textwrap
import unicodedata

from pinfetch import sysinfo

ANSI = re.compile(r"\x1b\[[0-9;?]*[ -/]*[@-~]|\x1b\][^\x07\x1b]*(\x07|\x1b\\)")
RESET = "\x1b[0m"


def color(n):
    """Terminal palette color 0-7, so boxes follow the user's kitty theme."""
    return f"\x1b[{30 + n}m"


BORDER = color(3)
TEXT = "\x1b[39m"
MAX_VALUE = 58


def width(text):
    """How many cells the text takes on screen (ignores colors, counts wide chars as 2)."""
    plain = ANSI.sub("", text)
    return sum(2 if unicodedata.east_asian_width(ch) in "WF" else 1 for ch in plain)


def cut(text, limit):
    if width(text) <= limit:
        return text
    out = ""
    for ch in text:
        if width(out + ch) > limit - 1:
            break
        out += ch
    return out + "…"


# A box: (title, tag, tag color, [info keys])
PRESETS = {
    "compact": {
        "about": "Two boxes (system and session) and a note box. About 12 rows tall.",
        "left": [
            ("System", "PC", 1, ["host", "cpu", "memory", "disk"]),
            ("Session", "OS", 4, ["os", "uptime", "battery", "datetime"]),
        ],
        "note": True,
    },
    "minimal": {
        "about": "One small box. About 6 rows tall.",
        "left": [
            ("System", "OS", 4, ["os", "uptime", "memory", "datetime"]),
        ],
        "note": False,
    },
    "full": {
        "about": "Four boxes with most of the info, and a note box. About 26 rows tall.",
        "left": [
            ("Hardware", "PC", 1, ["host", "cpu", "gpu", "memory", "disk"]),
            ("Software", "OS", 4, ["os", "kernel", "packages", "terminal", "shell"]),
            ("Desktop", "DE", 5, ["de", "wm", "display"]),
            ("Session", "UP", 2, ["uptime", "battery", "datetime"]),
        ],
        "note": True,
    },
}


def _box(title, rows, inner):
    """rows are already colored strings; inner is the width inside the borders."""
    fill = inner + 2 - width(title)
    top = BORDER + "┌" + "─" * (fill // 2) + title + "─" * (fill - fill // 2) + "┐"
    out = [top]
    for row in rows:
        out.append(BORDER + "│ " + RESET + row + " " * (inner - width(row)) + BORDER + " │")
    out.append(BORDER + "└" + "─" * (inner + 2) + "┘")
    return out


def _info_rows(tag, tag_color, keys, info):
    rows = []
    for i, key in enumerate(keys):
        if i == 0:
            prefix = "□" + tag
        elif i == len(keys) - 1:
            prefix = " └─"
        else:
            prefix = " ├─"
        value = cut(info.get(key, "n/a"), MAX_VALUE)
        rows.append(color(tag_color) + prefix + " " + TEXT + value)
    return rows


def _note_rows(text, inner, height):
    lines = textwrap.wrap(text, inner) or [""]
    lines = [line.center(inner).rstrip() for line in lines[:height]]
    top = (height - len(lines)) // 2
    return [""] * top + [TEXT + l for l in lines] + [""] * (height - top - len(lines))


def render_preset(name, cfg):
    preset = PRESETS.get(name) or PRESETS["compact"]
    keys = [k for _t, _tag, _c, ks in preset["left"] for k in ks]
    info = sysinfo.collect(keys)

    boxes = [(t, _info_rows(tag, c, ks, info)) for t, tag, c, ks in preset["left"]]
    inner = max(max(width(r) for r in rows) for _t, rows in boxes)
    inner = max(inner, max(width(t) + 4 for t, _r in boxes))
    left = []
    for title, rows in boxes:
        left += _box(title, rows, inner)

    if not preset["note"] or not cfg.get("note_text", "").strip():
        return left

    note_inner = 24
    first_box_rows = len(boxes[0][1])
    note = _box(cfg.get("note_title") or "Note",
                _note_rows(cfg["note_text"], note_inner, first_box_rows), note_inner)
    gap = "   "
    out = []
    for i, line in enumerate(left):
        right = note[i] if i < len(note) else ""
        out.append(line + RESET + (gap + right if right else ""))
    return out


def _run_lines(argv, shell=False):
    try:
        out = subprocess.run(argv, capture_output=True, text=True, timeout=15, shell=shell,
                             env=dict(os.environ, CLICOLOR_FORCE="1")).stdout
    except (subprocess.SubprocessError, OSError) as exc:
        return [f"pinfetch: could not run the content command ({exc})"]
    lines = out.rstrip("\n").split("\n")
    while lines and not ANSI.sub("", lines[-1]).strip():
        lines.pop()
    return lines


def render(cfg):
    """Return the content as a list of lines (they may contain colors)."""
    spec = cfg.get("content", "preset:compact").strip()
    kind, _, value = spec.partition(":")
    kind = kind.strip().lower()
    value = value.strip()

    if kind == "preset":
        return render_preset(value or "compact", cfg)
    if kind == "fastfetch":
        exe = sysinfo.fastfetch_path()
        if not exe:
            return ["pinfetch: fastfetch is not installed."]
        return _run_lines([exe, "-c", os.path.expanduser(value), "--logo", "none", "--pipe", "false"])
    if kind == "cmd":
        return _run_lines(value, shell=True)
    return [f"pinfetch: unknown content '{spec}'.",
            "Use preset:NAME, fastfetch:PATH or cmd:COMMAND."]
