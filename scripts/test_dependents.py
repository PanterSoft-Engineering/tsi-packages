#!/usr/bin/env python3
"""Self-check for dependents.py: python3 scripts/test_dependents.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dependents as dp


def main():
    # Both dependency kinds count, at package level and inside "versions".
    assert dp.deps_of({"dependencies": ["a"], "build_dependencies": ["b"]}) == {"a", "b"}
    assert dp.deps_of({"versions": [{"dependencies": ["a"]}, {"build_dependencies": ["c"]}]}) == {"a", "c"}
    rev = {"x": {"y"}, "y": {"z"}}
    dp.reverse_graph = lambda: rev
    # Default: direct dependents only; --all follows the chain; input stays first.
    assert dp.dependents(["x"]) == ["x", "y"], dp.dependents(["x"])
    assert dp.dependents(["x"], transitive=True) == ["x", "y", "z"]
    assert dp.dependents(["q"]) == ["q"]
    print("ok")


if __name__ == "__main__":
    main()
