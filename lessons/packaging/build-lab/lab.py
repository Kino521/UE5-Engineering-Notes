"""Pak EX03–11: deterministic paper models, not an implementation of Unreal Engine."""
from argparse import ArgumentParser
from collections import deque
from dataclasses import dataclass
import re

from real_pak import BASE, V11, V12


def discover(roots, edges):
    """Breadth first. One witness per reached node. Cycles are allowed."""
    previous = dict.fromkeys(roots)
    todo = deque(previous)
    while todo:
        here = todo.popleft()
        for child in edges.get(here, ()):
            if child not in previous:
                previous[child] = here
                todo.append(child)
    return previous


def groups(existing, manager_ids, ancestors):
    """ancestors maps each id to ALL its known parents. No platform defaults."""
    raw = set(existing)
    raw.update(i for i in manager_ids if i >= 0)
    return raw, {i for i in raw if not (ancestors.get(i, set()) & raw)}


def volumes(sizes, limit):
    """Ordered, indivisible items in arbitrary units. Positive limit only."""
    if limit <= 0:
        raise ValueError("choose a positive limit")
    result, current, used = [], [], 0
    for size in sizes:
        if size < 0 or size > limit:
            raise ValueError(f"item {size} cannot fit an empty volume of {limit}")
        if used + size > limit:
            result.append(current)
            current, used = [], 0
        current.append(size)
        used += size
    if current:
        result.append(current)
    return result


def plan(requests, requires):
    """A project-side installation contract. Unlike asset references, no cycles."""
    result, active, done = [], set(), set()

    def visit(group):
        if group in done:
            return
        if group in active:
            raise ValueError(f"cyclic prerequisite: {group}")
        if group not in requires:
            raise ValueError(f"unknown group: {group}")
        active.add(group)
        for parent in requires[group]:
            visit(parent)
        active.remove(group)
        done.add(group)
        result.append(group)

    for group in requests:
        visit(group)
    return result


def traffic(where):
    # (map, event, fraction in tenths)
    users = [(0, 0, 5), (1, 0, 2), (0, 1, 2), (1, 1, 1)]
    bills = []
    for m, e, _ in users:
        copies = {"start": 1, "both": m + e, "shared": int(bool(m or e))}[where]
        bills.append(50 + 36*m + 20*e + 8*copies)
    return bills, sum(b*user[2] for b, user in zip(bills, users)) / 10


def diff(old, target):
    """Full desired set in, sparse replacements and tombstones out."""
    writes = {k: v for k, v in target.items() if k not in old or old[k] != v}
    return writes, set(old) - set(target)


def overlay(old, *patches):
    """Illustrative low to high precedence, no mount-root or equal-order logic."""
    result = dict(old)
    for writes, deleted in patches:
        if set(writes) & deleted:
            raise ValueError("write/delete collision")
        for key in deleted:
            result.pop(key, None)
        result.update(writes)
    return result


SAMPLE = ("$NUM_ENTRIES = 1\n$BUILD_ID = Lab11\n"
          "v11_P.pak\t608\tevent-v11\t1001\t/Windows/v11_P.pak\n")


def check_manifest(text, build, required):
    """Strict classroom subset. Validates labels, NOT the bytes or authenticity."""
    lines = text.splitlines()
    if len(lines) < 2 or lines[1] != "$BUILD_ID = " + build or not build:
        raise ValueError("bad BUILD_ID")
    if lines[0] != f"$NUM_ENTRIES = {len(lines)-2}":
        raise ValueError("entry count mismatch")
    seen, chunks = set(), {}
    for line in lines[2:]:
        fields = line.split("\t")
        if len(fields) != 5:
            raise ValueError("expected five tab-separated fields")
        name, length, version, group, url = fields
        if not re.fullmatch(r"[A-Za-z0-9_-]+\.pak", name) or name in seen:
            raise ValueError("unexpected or duplicate filename")
        if not re.fullmatch(r"[1-9][0-9]*", length) or not group.isdecimal():
            raise ValueError("bad size or chunk number")
        if not version.strip() or url != "/Windows/" + name:
            raise ValueError("bad version or sample URL")
        seen.add(name)
        chunks.setdefault(int(group), []).append((name, int(length), version))
    missing = set(required) - set(chunks)
    if missing:
        raise ValueError(f"missing required chunks: {sorted(missing)}")
    return chunks


def compare_io(before, after):
    """Toy I/O identities to content tokens. No container parsing or deletion."""
    common = before.keys() & after.keys()
    return {"added": sorted(after.keys() - before.keys()),
            "changed": sorted(k for k in common if before[k] != after[k]),
            "same": sorted(k for k in common if before[k] == after[k]),
            "old_only": sorted(before.keys() - after.keys())}


@dataclass(frozen=True)
class Record:
    # One immutable value represents one durable write. No real storage or I/O.
    confirmed: str
    pending: str = ""
    trial: str = ""

    def ready(self, version, complete):
        if not complete or not version or self.pending or self.trial:
            raise ValueError("not a complete, independent candidate")
        return Record(self.confirmed, pending=version)

    def boot(self):
        if self.trial:
            return Record(self.confirmed), self.confirmed
        if self.pending:
            return Record(self.confirmed, trial=self.pending), self.pending
        return self, self.confirmed

    def accept(self, version, *, text, marker, world, business):
        if not self.trial or self.trial != version:
            raise ValueError("stale trial")
        if not all((text, marker, world, business)):
            return Record(self.confirmed)
        return Record(version)


def demo_cook():
    graph = {"L_Start": ["M_Lobby"], "M_Lobby": ["T_Frame"]}
    for roots in (["L_Start"], ["L_Start", "T_Poster"]):
        print(roots, "first request came from", discover(roots, graph))


def demo_chunks():
    for ids in ([1001, 1002, -1], [0, 1001, 1002]):
        raw, kept = groups([1001], ids, {1001: {0}, 1002: {0}})
        print("candidates", sorted(raw), "after ancestor check", sorted(kept))


def demo_layout():
    for where in ("start", "both", "shared"):
        print(where, traffic(where))
    print("install", plan([1001, 1002], {0: [], 1003: [0], 1001: [1003], 1002: [1003]}))


def demo_patch():
    a, b = diff(BASE, V11), diff(BASE, V12)
    for name, ops in (("11", [a]), ("12", [b]), ("11+12", [a, b])):
        print(name, overlay(BASE, *ops))


def demo_manifest():
    for sample in (SAMPLE, SAMPLE.replace("1001", "1099"), SAMPLE.replace("\t", " ")):
        try:
            print(check_manifest(sample, "Lab11", {1001}))
        except ValueError as error:
            print("rejected:", error)


def demo_release():
    pending = Record("1.1").ready("1.2", complete=True)
    trial, selected = pending.boot()
    print("trial", selected, trial)
    print("interrupted; next boot", trial.boot())
    accepted = trial.accept("1.2", text=True, marker=True, world=True, business=True)
    print("accepted; next boot", accepted.boot())


DEMOS = {
    "cook": demo_cook, "chunks": demo_chunks,
    "volumes": lambda: print(volumes([6, 4, 7], 10)), "layout": demo_layout,
    "patch": demo_patch, "manifest": demo_manifest,
    "io": lambda: print(compare_io({"A": "a1", "B": "b1", "D": "d1"},
                                   {"A": "a1", "B": "b2", "C": "c1"})),
    "release": demo_release,
}

if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("example", nargs="?", default="all", choices=[*DEMOS, "all"])
    choice = parser.parse_args().example
    for name, demo in DEMOS.items():
        if choice in ("all", name):
            print("\n==", name, "==")
            demo()
