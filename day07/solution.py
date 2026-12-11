import argparse
import re
import sys
from collections import defaultdict
from fractions import Fraction
from pathlib import Path
from typing import Dict, List, Tuple

RE_AT = re.compile(r"^([A-Z]+) is at (-?\d+),(-?\d+)$")
RE_FROM = re.compile(r"^([A-Z]+) is ([+-]?\d+),([+-]?\d+) from ([A-Z]+)$")
RE_BETWEEN = re.compile(r"^([A-Z]+) is between ([A-Z]+) and ([A-Z]+)$")


def read_input(file_path: Path) -> List[str]:
    """Reads location instruction lines from the input file."""
    if not file_path.exists():
        print(f"Error: {file_path} not found")
        sys.exit(1)
    return [line.strip() for line in file_path.read_text().splitlines() if line.strip()]


def resolve_locations(lines: List[str]) -> Dict[str, Tuple[int, int]]:
    """Resolves directly propagatable locations (fast path for Part 1)."""
    known: Dict[str, Tuple[int, int]] = {}
    from_rules: List[Tuple[str, int, int, str]] = []
    between_rules: List[Tuple[str, str, str]] = []

    for line in lines:
        if m := RE_AT.match(line):
            known[m.group(1)] = (int(m.group(2)), int(m.group(3)))
        elif m := RE_FROM.match(line):
            from_rules.append((m.group(1), int(m.group(2)), int(m.group(3)), m.group(4)))
        elif m := RE_BETWEEN.match(line):
            between_rules.append((m.group(1), m.group(2), m.group(3)))
        else:
            raise ValueError(f"Unrecognized instruction: {line}")

    changed = True
    while changed:
        changed = False
        for y, dx, dy, x in from_rules:
            if y not in known and x in known:
                known[y] = (known[x][0] + dx, known[x][1] + dy)
                changed = True
            elif x not in known and y in known:
                known[x] = (known[y][0] - dx, known[y][1] - dy)
                changed = True
        for z, x, y in between_rules:
            if z not in known and x in known and y in known:
                known[z] = ((known[x][0] + known[y][0]) // 2, (known[x][1] + known[y][1]) // 2)
                changed = True
            elif x not in known and z in known and y in known:
                known[x] = (2 * known[z][0] - known[y][0], 2 * known[z][1] - known[y][1])
                changed = True
            elif y not in known and z in known and x in known:
                known[y] = (2 * known[z][0] - known[x][0], 2 * known[z][1] - known[x][1])
                changed = True
    return known


def solve_target(lines: List[str], target: str, known: Dict[str, Tuple[int, int]] | None = None) -> str:
    """Solves exact coordinates for `target` via Union-Find offset compression + sparse elimination."""
    if known is None:
        known = resolve_locations(lines)
    if target in known:
        x, y = known[target]
        return f"{x},{y}"

    parent: Dict[str, str] = {}
    offset: Dict[str, Tuple[int, int]] = {}

    def find(v: str) -> str:
        if v not in parent:
            parent[v] = v
            offset[v] = (0, 0)
            return v
        path = []
        while parent[v] != v:
            path.append(v)
            v = parent[v]
        root = v
        for node in reversed(path):
            p = parent[node]
            offset[node] = (offset[node][0] + offset[p][0], offset[node][1] + offset[p][1])
            parent[node] = root
        return root

    between_raw: List[Tuple[str, str, str]] = []
    for line in lines:
        if m := RE_FROM.match(line):
            y, dx, dy, x = m.group(1), int(m.group(2)), int(m.group(3)), m.group(4)
            if y in known and x in known:
                continue
            ry, rx = find(y), find(x)
            if ry != rx:
                ox, oy = offset[x], offset[y]
                parent[ry] = rx
                offset[ry] = (ox[0] - oy[0] + dx, ox[1] - oy[1] + dy)
        elif m := RE_BETWEEN.match(line):
            between_raw.append((m.group(1), m.group(2), m.group(3)))

    root_known: Dict[str, Tuple[int, int]] = {}
    for v, val in known.items():
        r = find(v)
        ov = offset[v]
        root_known[r] = (val[0] - ov[0], val[1] - ov[1])

    target_root = find(target)
    if target_root in root_known:
        ox, oy = offset[target]
        return f"{root_known[target_root][0] + ox},{root_known[target_root][1] + oy}"

    rows: List[Tuple[Dict[str, Fraction], Fraction, Fraction]] = []
    for z, x, y in between_raw:
        coeffs: Dict[str, int] = defaultdict(int)
        rx_val, ry_val = 0, 0
        for var, mult in ((z, 2), (x, -1), (y, -1)):
            r = find(var)
            ov = offset[var]
            if r in root_known:
                rx_val -= mult * (root_known[r][0] + ov[0])
                ry_val -= mult * (root_known[r][1] + ov[1])
            else:
                coeffs[r] += mult
                rx_val -= mult * ov[0]
                ry_val -= mult * ov[1]
        clean = {k: Fraction(v) for k, v in coeffs.items() if v != 0}
        if clean:
            rows.append((clean, Fraction(rx_val), Fraction(ry_val)))

    var_to_rows: Dict[str, set[int]] = defaultdict(set)
    for i, (c, _, _) in enumerate(rows):
        for v in c:
            var_to_rows[v].add(i)

    active_rows = set(range(len(rows)))
    while True:
        best_v = None
        best_deg = 10**9
        for v, rset in list(var_to_rows.items()):
            rset &= active_rows
            if not rset:
                del var_to_rows[v]
                continue
            if v == target_root:
                continue
            d = len(rset)
            if d < best_deg:
                best_deg = d
                best_v = v
                if d == 1:
                    break
        if best_v is None:
            break

        rlist = list(var_to_rows[best_v])
        if len(rlist) == 1:
            r = rlist[0]
            active_rows.remove(r)
            for v in rows[r][0]:
                var_to_rows[v].discard(r)
            continue

        piv = min(rlist, key=lambda r: len(rows[r][0]))
        pc, prx, pry = rows[piv]
        pcoef = pc[best_v]
        active_rows.remove(piv)
        for v in pc:
            var_to_rows[v].discard(piv)

        for r in rlist:
            if r == piv:
                continue
            rc, rrx, rry = rows[r]
            factor = rc[best_v] / pcoef
            for v, cv in pc.items():
                nv = rc.get(v, Fraction(0)) - factor * cv
                if nv == 0:
                    if v in rc:
                        del rc[v]
                        var_to_rows[v].discard(r)
                else:
                    if v not in rc:
                        var_to_rows[v].add(r)
                    rc[v] = nv
            rows[r] = (rc, rrx - factor * prx, rry - factor * pry)

    for r in active_rows:
        rc, rrx, rry = rows[r]
        if len(rc) == 1 and target_root in rc:
            coef = rc[target_root]
            xv = rrx / coef
            yv = rry / coef
            assert xv.denominator == 1 and yv.denominator == 1
            ox, oy = offset[target]
            return f"{int(xv) + ox},{int(yv) + oy}"

    raise ValueError(f"Could not uniquely determine coordinates of {target}")


def solve_part1(lines: List[str]) -> str:
    return solve_target(lines, "SHOVEL")


def solve_part2(lines: List[str]) -> str:
    return solve_target(lines, "X")


def main():
    parser = argparse.ArgumentParser(description="AoC 2026 Day 7 Solution")
    parser.add_argument("input_file", nargs="?", default="input.txt", help="Input file path")
    args = parser.parse_args()

    lines = read_input(Path(args.input_file))
    known = resolve_locations(lines)
    print(f"Part 1: {solve_target(lines, 'SHOVEL', known)}")
    if any(re.search(r"\bX\b", line) for line in lines):
        print(f"Part 2: {solve_target(lines, 'X', known)}")


if __name__ == "__main__":
    main()
