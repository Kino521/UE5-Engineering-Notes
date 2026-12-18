"""Read-only teaching audit for conventional UnrealPak -List text output."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys

PREFIX = re.compile(r'^.*?LogPakFile:\s*(?:Display:\s*)?')
ROW = re.compile(r'^"([^"\r\n]+)"\s+offset:\s*(\d+),\s*size:\s*(\d+) bytes,\s*sha1:\s*([0-9a-fA-F]{40}),\s*compression:\s*(.+?)\.$')
TOTAL = re.compile(r'^(\d+) files? \(\d+ bytes\), \((\d+) filtered bytes\)\.$')
ERROR = re.compile(r'\b(?:Log\w+:\s*(?:Error|Fatal):|Fatal error:)', re.I)


def parse_listing(text):
    if ERROR.search(text):
        raise ValueError('tool reported error/fatal')
    mount = None
    total = None
    entries = {}
    for line in text.splitlines():
        if not PREFIX.match(line):
            continue
        s = PREFIX.sub('', line, count=1).strip()
        if s.lower().startswith('mount point '):
            if mount is not None:
                raise ValueError('multiple mount points')
            mount = s[len('mount point '):].replace('\\', '/')
            if not mount or not mount.endswith('/'):
                raise ValueError('unsupported mount point syntax')
        elif s.startswith('"'):
            m = ROW.fullmatch(s)
            if mount is None or m is None:
                raise ValueError('unsupported entry format or missing mount point')
            name, offset, size, sha1, compression = m.groups()
            name = name.replace('\\', '/')
            if name.startswith('/') or any(p in ('', '.', '..') for p in name.split('/')):
                raise ValueError('unsupported relative entry name')
            key = mount + name
            if key in entries:
                raise ValueError('duplicate listed path')
            entries[key] = dict(offset=int(offset), size=int(size), sha1=sha1.lower(), compression=compression)
        elif (m := TOTAL.fullmatch(s)) is not None:
            if total is not None or int(m[2]) != 0:
                raise ValueError('multiple or filtered summaries')
            total = int(m[1])
    if mount is None or total is None or total != len(entries):
        raise ValueError('incomplete or unsupported listing (mount/count mismatch)')
    return entries


def compare(entries, expected):
    if not isinstance(expected, list) or not all(isinstance(s, str) and s for s in expected):
        raise ValueError('expected manifest must be a JSON string array')
    if len(set(expected)) != len(expected):
        raise ValueError('duplicate expected path')
    return {'missing': sorted(set(expected) - entries.keys()),
            'extra': sorted(entries.keys() - set(expected))}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--unrealpak', type=Path, required=True)
    p.add_argument('--pak', type=Path, required=True)
    p.add_argument('--expected', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True, help='new report directory')
    a = p.parse_args()
    try:
        exe, pak = a.unrealpak.resolve(strict=True), a.pak.resolve(strict=True)
        if not exe.is_file() or not pak.is_file() or pak.suffix.lower() != '.pak':
            raise ValueError('expected executable and .pak file')
        expected = json.loads(a.expected.read_text(encoding='utf-8-sig'))
        compare({}, expected)
        a.out.mkdir(parents=False, exist_ok=False)
    except (OSError, ValueError) as e:
        print(f'INPUT ERROR: {e}', file=sys.stderr)
        return 2
    report = {'tool': str(exe), 'pak': str(pak), 'exit_code': None, 'status': 'unverified'}
    code = 2
    try:
        r = subprocess.run([str(exe), str(pak), '-List'], stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT, timeout=120, check=False)
        (a.out / 'unrealpak.log').write_bytes(r.stdout)
        report['exit_code'] = r.returncode
        if r.returncode != 0:
            raise ValueError('UnrealPak failed; inspect log')
        entries = parse_listing(r.stdout.decode('utf-8-sig', errors='strict'))
        report.update(compare(entries, expected), entries=entries)
        code = 1 if report['missing'] or report['extra'] else 0
        report['status'] = 'path_mismatch' if code else 'paths_match_only'
    except (OSError, ValueError, subprocess.TimeoutExpired) as e:
        if isinstance(e, subprocess.TimeoutExpired):
            (a.out / 'unrealpak.log').write_bytes(e.output or b'')
        report['error'] = str(e)
    (a.out / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(report['status'])
    return code


if __name__ == '__main__':
    sys.exit(main())
