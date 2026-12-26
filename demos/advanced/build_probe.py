"""UE5 lessons 41–46. C++17 compiler model, not a UBT build.
Run: python3 build_probe.py     Requires g++ or clang++ on Linux.
"""
from pathlib import Path
import shutil
import subprocess
import tempfile

def main():
    cxx = shutil.which("g++") or shutil.which("clang++")
    if not cxx:
        raise SystemExit("Install g++ or clang++ for this exercise.")
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        def write(name, body):
            (root / name).write_text(body + "\n", encoding="utf-8")

        def run(label, args, expected_failure=None):
            r = subprocess.run([cxx, "-std=c++17", *args], cwd=root,
                               text=True, capture_output=True)
            if expected_failure:
                if r.returncode == 0 or expected_failure not in r.stderr:
                    raise RuntimeError(label + "\n" + r.stderr)
            elif r.returncode:
                raise RuntimeError(label + "\n" + r.stderr)
            print(label, "expected rejection" if expected_failure else "OK")

        (root / "Public").mkdir()
        write("Public/BagScore.h", "#pragma once\nint BagScore(int base, int extra);")
        write("Score.cpp", '#include "BagScore.h"\nint BagScore(int b,int e){return b+e;}')
        write("Game.cpp", '#include "BagScore.h"\nint main(){return BagScore(42,8)==50?0:1;}')
        run("41 missing include", ["-c","Game.cpp"], "BagScore.h")
        run("41 compile client", ["-IPublic","-c","Game.cpp"])
        run("46 missing implementation", ["Game.o","-o","game"], "BagScore")
        run("46 compile provider", ["-IPublic","-c","Score.cpp"])
        run("46 link both", ["Game.o","Score.o","-o","game"])
        subprocess.run([str(root / "game")], cwd=root, check=True)
        write("Other.cpp", '#include "BagScore.h"')
        write("Panel.cpp", "int Show(){return BagScore(42,8);}")
        write("Combined.cpp", '#include "Other.cpp"\n#include "Panel.cpp"')
        run("45 combined", ["-IPublic","-c","Combined.cpp"])
        run("45 isolated", ["-IPublic","-c","Panel.cpp"], "BagScore")
        write("Panel.cpp", '#include "BagScore.h"\nint Show(){return BagScore(42,8);}')
        run("45 fixed", ["-IPublic","-c","Panel.cpp"])
        write("Score.cpp", '#include "BagScore.h"\nint BagScore(long b,int e){return b+e;}')
        run("46 compile overload", ["-IPublic","-c","Score.cpp"])
        run("46 signature mismatch", ["Game.o","Score.o","-o","game"], "BagScore")
        print("Done. All expected outcomes verified.")

if __name__ == "__main__":
    main()
