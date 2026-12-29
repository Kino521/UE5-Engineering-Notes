"""EX01 练习。用 UnrealPak -List 检查一个独立 Windows 打包目录中的两个文件。"""

import argparse
import os
from pathlib import Path
import posixpath
import re
import subprocess
import sys


def list_files(tool, pak):
    result = subprocess.run(
        [str(tool), str(pak), "-List", "-UTF8Output", "-NoLog"],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=120,
        encoding="utf-8", errors="replace",
    )
    log = result.stdout.replace("\\", "/")
    if result.returncode or re.search(r":\s*(?:Fatal )?Error:", log, re.I):
        raise ValueError(f"UnrealPak 列表命令失败（退出码 {result.returncode}）\n{log[-600:]}")

    # 单文件 Pak 可能只列文件名，目录在 mount point 中。
    mounts = re.findall(r'with mount point "([^"]*)"', log, re.I)
    entries = re.findall(r'"([^"\r\n]+)"\s+offset:', log, re.I)
    count = re.search(r"(\d+) files \(\d+ bytes\)", log)
    if len(mounts) != 1 or not count or int(count[1]) != len(entries):
        raise ValueError("无法完整解析 UnrealPak -List，请手动核对挂载点、文件条目和总数。")
    return [posixpath.normpath(f"{mounts[0]}/{name}") for name in entries]


def check(args):
    root = args.paks.resolve()
    tool = args.tool.resolve()
    if not root.is_dir() or not tool.is_file():
        raise ValueError("请检查 --paks 目录和 --tool 可执行文件路径。")
    paks = []

    def fail(error):
        raise error

    for folder, _, names in os.walk(root, onerror=fail):
        for name in names:
            path = Path(folder) / name
            if path.suffix.lower() in {".ucas", ".utoc"}:
                raise ValueError(f"发现 IoStore 文件 {path.name}，只查 Pak 无法判断本次结果。")
            if path.suffix.lower() == ".pak":
                paks.append(path)
    if not paks:
        raise ValueError("目录中没有 .pak 文件。")

    ext = "svg" if args.svg else "uasset"
    if args.svg:
        print("SVG 演示只验证普通文件的装箱与查找，不能证明 UE 的 Cook 或分包规则生效。")
    expected = {
        f"T_Frame.{ext}": {0} if args.case == "A" else {1001, 1002},
        f"T_Poster.{ext}": {1001},
    }
    found = {name: set() for name in expected}
    success = True
    for pak in sorted(paks):
        print(pak.relative_to(root))
        try:
            files = list_files(tool, pak)
            chunk = re.match(r"pakchunk(\d+)(?:[-_]|$)", pak.stem, re.I)
            hits = 0
            for name in expected:
                suffix = f"/Content/PakLab/Art/{name}".casefold()
                for path in files:
                    if path.casefold().endswith(suffix):
                        print(f"  {path}")
                        if not chunk:
                            raise ValueError("命中的 Pak 未按 pakchunk<编号> 命名，无法判断所属组。")
                        found[name].add(int(chunk[1]))
                        hits += 1
            if not hits:
                print("  未命中这两个文件")
        except (OSError, ValueError, subprocess.TimeoutExpired) as error:
            print(f"  检查失败，{error}")
            success = False

    for name, wanted in expected.items():
        print(f"{name}  预期 {sorted(wanted)}  查到 {sorted(found[name])}")
        if found[name] != wanted:
            success = False
    print(f"实验 {args.case} " + ("通过" if success else "未通过"))
    return 0 if success else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tool", type=Path, required=True, help="UnrealPak.exe 路径")
    parser.add_argument("--paks", type=Path, required=True, help="只放本次实验产物的目录")
    parser.add_argument("--case", choices=("A", "B"), required=True)
    parser.add_argument("--svg", action="store_true", help="只检查同名 SVG 文件，默认检查 .uasset")
    try:
        sys.exit(check(parser.parse_args()))
    except (OSError, ValueError) as error:
        sys.exit(f"检查失败，{error}")
