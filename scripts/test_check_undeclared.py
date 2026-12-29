#!/usr/bin/env python3
"""Self-check for check-undeclared.py: python3 scripts/test_check_undeclared.py"""
import importlib.util
import json
import tempfile
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "check_undeclared", Path(__file__).resolve().parent / "check-undeclared.py")
cu = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cu)


def main():
    assert cu.parse_otool("/x/liba.dylib:\n\t/p/lib/libz.1.dylib (compatibility version 1.0.0)\n") == [
        "/p/lib/libz.1.dylib"]
    assert cu.parse_readelf(
        " 0x01 (NEEDED)  Shared library: [libz.so.1]\n 0x0e (SONAME) Library soname: [liba.so]\n") == ["libz.so.1"]

    with tempfile.TemporaryDirectory() as td:
        prefix = Path(td).resolve()
        lib = prefix / "install" / "lib"
        lib.mkdir(parents=True)
        for name in ("zlib", "png", "extra", "app", "stdc++"):
            d = prefix / "install" / f"{name}-1" / "lib"
            d.mkdir(parents=True)
            (d / f"lib{name}.so").write_bytes(cu.ELF + b"rest")
            (lib / f"lib{name}.so").symlink_to(d / f"lib{name}.so")
        (prefix / "db").mkdir()
        (prefix / "db" / "installed.json").write_text(json.dumps({"installed": [
            {"name": n, "version": "1", "install_path": str(prefix / "install" / f"{n}-1")}
            for n in ("zlib", "png", "extra", "app", "stdc++")]}))
        defs = {"zlib": {"1": []}, "png": {"1": ["zlib"]}, "extra": {"1": []}, "app": {"1": ["png"]}}
        links = {"app": ["libpng.so", "libzlib.so", "libextra.so", "libc.so.6", "libstdc++.so"], "png": ["libzlib.so"]}
        cu.needed = lambda p: links.get(Path(p).stem[3:], [])
        # zlib comes in through png and is fine; extra was merely installed; libc is the
        # system's and libstdc++ the compiler's.
        assert [(a, b) for a, b, _ in cu.undeclared(prefix, defs)] == [("app", "extra")]
        defs["app"]["1"].append("extra")
        assert cu.undeclared(prefix, defs) == []
    print("check-undeclared self-check passed")


if __name__ == "__main__":
    main()
