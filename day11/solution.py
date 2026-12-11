import argparse
import re
import sys
from pathlib import Path
from typing import List, Optional, Tuple

RE_INSTR = re.compile(
    r"^acc = (?:(acc \+ )(-?\d+)|(-?\d+)( - acc))(?: if acc ([<>]) (-?\d+))?$"
)

# Instruction tuple: (op: '+' or '-', x: int, cmp: '<' | '>' | None, y: int)
Instruction = Tuple[str, int, Optional[str], int]


def read_input(file_path: Path) -> List[Instruction]:
    """Parses warehouse logistics assembly instructions."""
    if not file_path.exists():
        print(f"Error: {file_path} not found")
        sys.exit(1)
    instrs: List[Instruction] = []
    for line in file_path.read_text().splitlines():
        line = line.strip()
        if not line:
            continue
        m = RE_INSTR.match(line)
        if not m:
            raise ValueError(f"Unrecognized instruction: {line}")
        if m.group(1) is not None:
            op = "+"
            x = int(m.group(2))
        else:
            op = "-"
            x = int(m.group(3))
        cmp_op = m.group(5)
        y = int(m.group(6)) if m.group(6) is not None else 0
        instrs.append((op, x, cmp_op, y))
    return instrs


def run_program(instrs: List[Instruction], acc: int) -> int:
    for op, x, cmp_op, y in instrs:
        if cmp_op == "<" and not (acc < y):
            continue
        if cmp_op == ">" and not (acc > y):
            continue
        if op == "+":
            acc = acc + x
        else:
            acc = x - acc
    return acc


def merge_intervals(intervals: List[Tuple[int, int]]) -> List[Tuple[int, int]]:
    if not intervals:
        return []
    intervals.sort()
    merged = [intervals[0]]
    for lo, hi in intervals[1:]:
        plo, phi = merged[-1]
        if lo <= phi + 1:
            if hi > phi:
                merged[-1] = (plo, hi)
        else:
            merged.append((lo, hi))
    return merged


def solve_part1(instrs: List[Instruction], item_id: int = 2026) -> int:
    return run_program(instrs, item_id)


def solve_part2(instrs: List[Instruction], target_item: int = 2026) -> int:
    """Inverts the piecewise-linear program over disjoint closed integer intervals."""
    intervals: List[Tuple[int, int]] = [(target_item, target_item)]
    for op, x, cmp_op, y in reversed(instrs):
        nxt: List[Tuple[int, int]] = []
        if cmp_op is None:
            if op == "+":
                for a, b in intervals:
                    nxt.append((a - x, b - x))
            else:
                for a, b in intervals:
                    nxt.append((x - b, x - a))
        elif cmp_op == "<":
            for a, b in intervals:
                if b >= y:
                    nxt.append((a if a >= y else y, b))
                if op == "+":
                    lo, hi = a - x, b - x
                else:
                    lo, hi = x - b, x - a
                if lo < y:
                    nxt.append((lo, hi if hi < y else y - 1))
        else:  # cmp_op == ">"
            for a, b in intervals:
                if a <= y:
                    nxt.append((a, b if b <= y else y))
                if op == "+":
                    lo, hi = a - x, b - x
                else:
                    lo, hi = x - b, x - a
                if hi > y:
                    nxt.append((lo if lo > y else y + 1, hi))
        intervals = merge_intervals(nxt)
    return sum(hi - lo + 1 for lo, hi in intervals)


def main():
    parser = argparse.ArgumentParser(description="AoC 2026 Day 11 Solution")
    parser.add_argument("input_file", nargs="?", default="input.txt", help="Input file path")
    args = parser.parse_args()

    instrs = read_input(Path(args.input_file))
    print(f"Part 1: {solve_part1(instrs)}")
    print(f"Part 2: {solve_part2(instrs)}")


if __name__ == "__main__":
    main()
