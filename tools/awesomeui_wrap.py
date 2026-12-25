#!/usr/bin/env python3
"""Build-time wrapper: make awesomeui's hardcoded UI labels translatable.

awesomeui (the QML/PySide widget submodule) sets many user-visible strings as
plain Python literals (QLabel('Devices'), .setText('Review Changes'),
title='Restore Changes', ...). They are not wrapped in a translate() call, so
Qt never looks them up and they can never be localized from a .ts.

This script rewrites those specific, known literals into
``QCoreApplication.translate("Nugget", <literal>)`` and adds the import/helper
to each touched file, so the runtime does a context-"Nugget" lookup that our
GoldenNuggetUI_zh_CN.qm satisfies. It is idempotent and only touches the exact
strings in STRINGS, so it survives minor upstream edits and never re-wraps.

Usage: python awesomeui_wrap.py <path/to/awesomeui/liquid>
"""
import re
import sys
import pathlib

# The exact literals awesomeui shows to the user (must match the .ts sources).
STRINGS = [
    "App default: ", "Brightness", "Check connection", "Check connection again",
    "Checking connection...", "Checking connection…", "Checking device readiness…",
    "Checking for connected devices...", "Choose which sections to restore.",
    "Confirm Restore", "Confirming connection…",
    "Connect and unlock your device to continue.", "Connected device",
    "Current operation", "Details ▴", "Details ▾", "Devices",
    "Don't unplug your phone during restore. Keep it connected, unlocked and awake.",
    "Enabled", "Hex color", "Icon tint color",
    "No changes selected. Choose a tweak or daemon first.", "No device connected",
    "No sections selected", "Not set", "Opacity", "Restore Changes",
    "Review Changes", "Save a preset to keep a configuration here.",
    "Selected changes are applied only after you confirm.",
    "The selected device changed. Choose the sections again.",
    "The selection or device changed. Please review it again.",
    "USB connection", "Update backup cache", "Wallpaper presets",
    "iPhone or iPad · USB connection",
]

HELPER = (
    "def _aw_tr(text):\n"
    "    from PySide6.QtCore import QCoreApplication\n"
    "    return QCoreApplication.translate(\"Nugget\", text)\n"
)

# Call sites we rewrite: constructor/keyword with a bare string literal.
_PATTERNS = [
    re.compile(r"(QLabel\(\s*)(['\"])(%s)\2" % "|".join(re.escape(s) for s in STRINGS)),
    re.compile(r"(\.setText\(\s*)(['\"])(%s)\2" % "|".join(re.escape(s) for s in STRINGS)),
    re.compile(r"(title=\s*)(['\"])(%s)\2" % "|".join(re.escape(s) for s in STRINGS)),
    re.compile(r"(label=\s*)(['\"])(%s)\2" % "|".join(re.escape(s) for s in STRINGS)),
    re.compile(r"(placeholderText=\s*)(['\"])(%s)\2" % "|".join(re.escape(s) for s in STRINGS)),
]


def _wrap_file(path: pathlib.Path) -> bool:
    text = path.read_text(encoding="utf-8")
    if "_aw_tr(" in text:
        return False  # already processed
    changed = False
    for pat in _PATTERNS:
        def repl(m):
            nonlocal changed
            changed = True
            return f"{m.group(1)}_aw_tr({m.group(2)}{m.group(3)}{m.group(2)})"
        text = pat.sub(repl, text)
    if not changed:
        return False
    # Append the self-contained helper at module end (no import insertion, so
    # we never land inside an indented block).
    if "def _aw_tr" not in text:
        text = text.rstrip("\n") + "\n\n" + HELPER
    path.write_text(text, encoding="utf-8")
    return True


def main():
    root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    touched = 0
    for f in sorted(root.rglob("*.py")):
        try:
            if _wrap_file(f):
                touched += 1
                print("wrapped:", f)
        except Exception as exc:  # never fail the build over one file
            print("skip:", f, exc)
    print("awesomeui_wrap: touched", touched, "files")


if __name__ == "__main__":
    main()
