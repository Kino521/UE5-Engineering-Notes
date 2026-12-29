"""EX02 / EX08. A traditional Pak experiment. No project, keys or network."""
from argparse import ArgumentParser
from pathlib import Path
import subprocess
import tempfile

BASE = {"Version.txt": b"Version=1", "Stable.txt": b"OK", "Old.txt": b"legacy"}
V11 = {"Version.txt": b"Version=2", "Stable.txt": b"OK", "New.txt": b"event"}
V12 = {**V11, "Version.txt": b"Version=1"}
ONLY = {**BASE, "Version.txt": b"Version=2"}
PREFIX = "../../../PakLab/Content/PakLab/"


def run_lab(exe, root):
    def run(tag, *args):
        cmd = [str(exe), *map(str, args), "-unattended", "-nopause", "-stdout",
               "-abslog=" + str(root / (tag + ".log"))]
        output = root / (tag + ".stdout.txt")
        with output.open("wb") as log:
            result = subprocess.run(cmd, cwd=root, stdout=log,
                                    stderr=subprocess.STDOUT, timeout=90)
        if result.returncode:
            raise RuntimeError(f"{tag} exit={result.returncode}, inspect {output}")
        return output.read_text(encoding="utf-8", errors="replace")

    def build(label, data, expected, base=None, deleted=False):
        src = root / label
        src.mkdir()
        rows = []
        for name, body in data.items():
            path = src / name
            path.write_bytes(body)
            rows.append(f'"{path.as_posix()}" "{PREFIX}{name}"')
        rsp = root / (label + ".rsp")
        rsp.write_text("\n".join(rows) + "\n", encoding="utf-8")
        pak = root / (label + ".pak")
        opts = []
        if base:
            tmp = src / "temp"
            tmp.mkdir()
            opts = [f"-GeneratePatch={base}", f"-TempFiles={tmp}"]
        run(label + "-build", pak, f"-Create={rsp}", *opts)
        if not pak.is_file() or not pak.stat().st_size:
            raise RuntimeError(f"No pak produced for {label}")
        listing = run(label + "-list", pak, "-List")
        live = run(label + "-live", pak, "-List", "-ExcludeDeleted")
        if deleted != ("Old.txt" in listing and "Old.txt" not in live):
            raise RuntimeError(f"Unexpected deletion flag for Old.txt in {label}")
        for name in set(BASE) | set(data):
            if (name in live) != (name in expected):
                raise RuntimeError(f"Unexpected live listing for {label}/{name}")
        dest = root / (label + "-extracted")
        dest.mkdir()
        run(label + "-read", pak, "-Extract", dest)
        paths = [p for p in dest.rglob("*") if p.is_file()]
        actual = {p.name: p.read_bytes() for p in paths}
        if len(paths) != len(expected) or actual != expected:
            raise RuntimeError(f"{label} live entries differ: {actual!r}")
        print(label, "bytes=", pak.stat().st_size, "live=", actual,
              "deleted=", ["Old.txt"] if deleted else [])
        return pak

    original = build("base", BASE, BASE)
    build("only_P", ONLY, {"Version.txt": b"Version=2"}, original)
    build("v11_P", V11, {"New.txt": b"event", "Version.txt": b"Version=2"}, original, deleted=True)
    build("v12_P", V12, {"New.txt": b"event"}, original, deleted=True)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("unrealpak", type=Path, help="Path to your trusted UnrealPak executable")
    parser.add_argument("--out", type=Path, default=Path.cwd(), help="Existing parent directory")
    args = parser.parse_args()
    if not args.unrealpak.is_file() or not args.out.is_dir():
        parser.error("Provide an executable and an existing output directory")
    folder = Path(tempfile.mkdtemp(prefix="PakLab-", dir=args.out.resolve()))
    print("Lab directory:", folder, flush=True)
    run_lab(args.unrealpak.resolve(), folder)
