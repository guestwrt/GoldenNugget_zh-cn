#!/usr/bin/env python3
"""Enumerate every user-visible string GoldenNugget looks up, and report which
are missing from a translation catalog.

Two extraction passes are merged:

1. pyside6-lupdate over the GUI/backend sources -> standard translate()/tr()/
   qsTr()/QT_TRANSLATE_NOOP literals with their real contexts.
2. An import-based sweep of the tweak/daemon DATA modules (registry,
   local_catalog, additional_daemon_controls, daemon_descriptions) plus the
   category tables. These strings are passed to helpers as *variables*
   (_tr(title), self.tr(spec.title)), which lupdate cannot see, so we read the
   actual values from the imported objects.

Prints a per-context "MISSING" report against the given .ts. Use it after an
upstream bump to find new strings to translate.

Usage:
  python extract.py <repo_root> <catalog.ts>
Run inside the app venv (backend modules are Qt-free so most import without
PySide6; awesomeui-backed modules need PySide6 on the path).
"""
import re
import sys
import html
import json
import pathlib
import subprocess


def lupdate_inventory(repo: pathlib.Path, out_ts: pathlib.Path):
    files = [str(p) for p in repo.glob("src/**/*.py")]
    files += [str(p) for p in repo.glob("src/**/*.qml")]
    files.append(str(repo / "main_app.py"))
    subprocess.run(["pyside6-lupdate", *files, "-ts", str(out_ts)], check=False)
    text = out_ts.read_text(encoding="utf-8") if out_ts.exists() else ""
    inv = {}
    for ctx in re.findall(r"<context>(.*?)</context>", text, re.S):
        nm = re.search(r"<name>(.*?)</name>", ctx, re.S)
        if not nm:
            continue
        inv.setdefault(nm.group(1).strip(), set()).update(
            html.unescape(s) for s in re.findall(r"<source>(.*?)</source>", ctx, re.S)
        )
    return inv


def import_inventory(repo: pathlib.Path):
    sys.path.insert(0, str(repo))
    nug = set()
    try:
        from src.tweaks import registry, local_catalog
        for mod in (registry, local_catalog):
            for s in getattr(mod, "SPECS", []):
                for a in ("title", "description"):
                    v = getattr(s, a, None)
                    if isinstance(v, str) and v.strip():
                        nug.add(v.strip())
    except Exception as exc:
        print("registry/local_catalog import failed:", exc)
    daem = set()
    try:
        from src.tweaks.additional_daemon_controls import ADDITIONAL_DAEMON_CONTROLS as ADC
        for _, (t, d) in ADC.items():
            daem.add(t.strip()); daem.add(d.strip())
        from src.tweaks.daemon_descriptions import DAEMON_DESCRIPTIONS as DD
        for v in DD.values():
            if isinstance(v, str):
                daem.add(v.strip())
        import src.gui.ios.daemon_categories as dc
        for x in getattr(dc, "CATEGORY_ORDER", []):
            daem.add(x.strip())
        for v in getattr(dc, "DAEMON_CATEGORIES", {}).values():
            if isinstance(v, str):
                daem.add(v.strip())
    except Exception as exc:
        print("daemon data import failed:", exc)
    return {"Nugget": nug, "QmlDaemonsContent": daem}


def main():
    repo = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    cat_path = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else repo / "src/qt/translations/GoldenNuggetUI_zh_CN.ts"
    master = repo / ".extract_master.ts"
    inv = lupdate_inventory(repo, master)
    for name, srcs in import_inventory(repo).items():
        inv.setdefault(name, set()).update(srcs)
    text = cat_path.read_text(encoding="utf-8")
    have = {}
    for ctx in re.findall(r"<context>(.*?)</context>", text, re.S):
        nm = re.search(r"<name>(.*?)</name>", ctx, re.S)
        if nm:
            have.setdefault(nm.group(1).strip(), set()).update(
                html.unescape(s) for s in re.findall(r"<source>(.*?)</source>", ctx, re.S)
            )
    report = {}
    for name, srcs in inv.items():
        if name in ("", "self._content"):
            continue
        miss = sorted(s for s in srcs if s not in have.get(name, set()))
        if miss:
            report[name] = miss
    print(json.dumps(report, ensure_ascii=False, indent=2))
    print("TOTAL missing:", sum(len(v) for v in report.values()))


if __name__ == "__main__":
    main()
