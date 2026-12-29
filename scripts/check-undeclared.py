#!/usr/bin/env python3
"""Report installed packages that link against a package they do not declare.

    check-undeclared.py <prefix> [packages-dir]

TSI builds against one shared prefix, so a configure script finds every library
that happens to be installed, declared or not. The result depends on what was
installed before, and on another machine the library is missing at run time.
This reads the dynamic dependencies of everything under <prefix>/install and
compares them with each definition's `dependencies`, followed transitively.
A library that is only a build dependency counts as undeclared: it may be
removed after the build.

Inspection only: runs otool (macOS) or readelf (Linux), never an installed
program. Exit: 0 when everything is declared, 1 otherwise.
"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

MACHO = {b"\xcf\xfa\xed\xfe", b"\xce\xfa\xed\xfe", b"\xca\xfe\xba\xbe"}
ELF = b"\x7fELF"
# Comes with the compiler; whatever gcc builds uses it and nobody declares gcc.
COMPILER_RUNTIME = ("libstdc++.", "libgcc_s.", "libgomp.", "libatomic.")


def load(packages_dir):
    """name -> {version: runtime dependencies}, from the catalogue."""
    out = {}
    for f in Path(packages_dir).glob("*.json"):
        data = json.loads(f.read_text())
        out[data["name"]] = {
            str(v.get("version")): [str(d).split("@")[0] for d in v.get("dependencies") or []]
            for v in data.get("versions", [data])
        }
    return out


def closure(name, version, defs):
    seen, todo = set(), list(defs.get(name, {}).get(version, []))
    while todo:
        dep = todo.pop()
        if dep not in seen:
            seen.add(dep)
            # The newest definition stands in for whichever version was built.
            todo += next(iter(defs.get(dep, {}).values()), [])
    return seen


def binaries(root):
    """Real files under `root` that are Mach-O or ELF."""
    for d, _, files in os.walk(root):
        for f in files:
            p = os.path.join(d, f)
            if os.path.islink(p) or not os.path.isfile(p):
                continue
            with open(p, "rb") as fh:
                magic = fh.read(4)
            if magic in MACHO or magic == ELF:
                yield p


def parse_otool(text):
    return re.findall(r"^\t(\S+) \(compatibility", text, re.M)


def parse_readelf(text):
    return re.findall(r"\(NEEDED\).*\[(.+?)\]", text)


def needed(path):
    if sys.platform == "darwin":
        return parse_otool(subprocess.run(["otool", "-L", path], capture_output=True, text=True).stdout)
    return parse_readelf(subprocess.run(["readelf", "-d", path], capture_output=True, text=True).stdout)


def owner(lib, install):
    """The install directory name that provides `lib`, or None for a system one."""
    base = os.path.basename(lib)
    path = Path(lib) if lib.startswith(str(install)) else install / "lib" / base
    if not path.exists():
        return None
    try:
        return path.resolve().relative_to(install.resolve()).parts[0]
    except ValueError:
        return None


def undeclared(prefix, defs):
    """[(package, library's package, example file)] for every undeclared link."""
    install = Path(prefix) / "install"
    recorded = json.loads((Path(prefix) / "db" / "installed.json").read_text())["installed"]
    dirs = {Path(p["install_path"]).name: (p["name"], p["version"]) for p in recorded}
    found = {}
    for dirname, (name, version) in sorted(dirs.items()):
        allowed = closure(name, version, defs) | {name}
        for b in binaries(install / dirname):
            for lib in needed(b):
                # A system path that TSI's lib directory also has is still the system's.
                if lib.startswith(("/usr/lib/", "/System/")):
                    continue
                if os.path.basename(lib).startswith(COMPILER_RUNTIME):
                    continue
                own = owner(lib, install)
                if own in dirs and dirs[own][0] not in allowed:
                    found.setdefault((name, dirs[own][0]), os.path.relpath(b, install))
    return [(a, b, f) for (a, b), f in found.items()]


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    packages = argv[1] if len(argv) > 1 else Path(__file__).resolve().parent.parent / "packages"
    problems = undeclared(argv[0], load(packages))
    for name, dep, example in problems:
        print(f"  ✗ {name} links against {dep} without declaring it ({example})")
    print(f"{len(problems)} undeclared link(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
