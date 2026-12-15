#!/usr/bin/env python3
"""List packages plus everything that depends on them (directly or not).

Usage: dependents.py [--all] PKG [PKG...]
Prints one name per line: the given packages first, then the packages that
list one of them as a dependency, sorted. --all follows the chain to every
transitive dependent (for ncurses that is most of the catalogue). Used to build what a change can break, e.g. a new
ncurses link name breaks lame, zsh and tmux, not ncurses itself.
Both "dependencies" and "build_dependencies" count, at package level and in
every entry of "versions".
"""

import sys
from pathlib import Path

from lib_json import load_json

PACKAGES = Path(__file__).resolve().parent.parent / "packages"


def deps_of(data):
    entries = data.get("versions") or [data]
    out = set()
    for e in entries:
        out.update(e.get("dependencies") or [])
        out.update(e.get("build_dependencies") or [])
    out.update(data.get("dependencies") or [])
    out.update(data.get("build_dependencies") or [])
    return out


def reverse_graph():
    rev = {}
    for f in PACKAGES.glob("*.json"):
        for dep in deps_of(load_json(f)):
            rev.setdefault(dep, set()).add(f.stem)
    return rev


def dependents(pkgs, transitive=False):
    rev = reverse_graph()
    seen, todo = set(pkgs), list(pkgs)
    while todo:
        for d in rev.get(todo.pop(), ()):
            if d not in seen:
                seen.add(d)
                if transitive:
                    todo.append(d)
    return list(pkgs) + sorted(seen - set(pkgs))


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--all"]
    if not args:
        sys.exit(__doc__)
    print("\n".join(dependents(args, "--all" in sys.argv)))
