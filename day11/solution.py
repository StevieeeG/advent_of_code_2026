import argparse
import bisect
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


def solve_part1(instrs: List[Instruction], item_id: int = 2026) -> int:
    return run_program(instrs, item_id)


def solve_part2(instrs: List[Instruction], target_item: int = 2026) -> int:
    """Inverts the piecewise-linear program using lazy affine transforms and zero-sort bisect."""
    ivs: List[Tuple[int, int]] = [(target_item, target_item)]
    sign = 1
    offset = 0
    neg_inf = -10**30
    pos_inf = 10**30

    def materialize():
        nonlocal ivs, sign, offset
        if sign == 1:
            if offset != 0:
                off = offset
                ivs = [(a + off, b + off) for a, b in ivs]
                offset = 0
        else:
            off = offset
            ivs = [(off - b, off - a) for a, b in reversed(ivs)]
            sign = 1
            offset = 0

    first_cond = -1
    for i, (_, _, cmp_op, _) in enumerate(instrs):
        if cmp_op is not None:
            first_cond = i
            break

    for step_idx in range(len(instrs) - 1, -1, -1):
        op, x, cmp_op, y = instrs[step_idx]
        if cmp_op is None:
            if step_idx < first_cond:
                continue
            if op == "+":
                offset -= x
            else:
                sign = -sign
                offset = x - offset
            continue

        materialize()

        # On the final conditional (earliest in program), directly sum lengths without allocating
        if step_idx == first_cond:
            total = 0
            if cmp_op == "<":
                idx = bisect.bisect_left(ivs, (y, neg_inf))
                if idx > 0 and ivs[idx - 1][1] >= y:
                    total += ivs[idx - 1][1] - y + 1
                for a, b in ivs[idx:]:
                    total += b - a + 1
                if op == "+":
                    lim = y + x
                    for a, b in ivs:
                        if a >= lim:
                            break
                        hi = b - x
                        total += (hi if hi < y else y - 1) - (a - x) + 1
                else:
                    lim = x - y
                    for a, b in reversed(ivs):
                        if b <= lim:
                            break
                        hi = x - a
                        total += (hi if hi < y else y - 1) - (x - b) + 1
            else:
                idx = bisect.bisect_right(ivs, (y, pos_inf))
                if idx > 0:
                    for a, b in ivs[: idx - 1]:
                        total += b - a + 1
                    a, b = ivs[idx - 1]
                    total += (b if b <= y else y) - a + 1
                if op == "+":
                    lim = y + x
                    idx2 = bisect.bisect_right(ivs, (lim, pos_inf))
                    if idx2 > 0 and ivs[idx2 - 1][1] > lim:
                        total += (ivs[idx2 - 1][1] - x) - (y + 1) + 1
                    for a, b in ivs[idx2:]:
                        total += b - a + 1
                else:
                    lim = x - y
                    idx2 = bisect.bisect_left(ivs, (lim, neg_inf))
                    for a, b in reversed(ivs[:idx2]):
                        lo = x - b
                        total += (x - a) - (lo if lo > y else y + 1) + 1
            return total

        if cmp_op == "<":
            if op == "+":
                lim = y + x
                branch_true = []
                for a, b in ivs:
                    if a >= lim:
                        break
                    hi = b - x
                    branch_true.append((a - x, hi if hi < y else y - 1))
            else:
                lim = x - y
                branch_true = []
                for a, b in reversed(ivs):
                    if b <= lim:
                        break
                    hi = x - a
                    branch_true.append((x - b, hi if hi < y else y - 1))

            idx = bisect.bisect_left(ivs, (y, neg_inf))
            branch_false = []
            if idx > 0 and ivs[idx - 1][1] >= y:
                branch_false.append((y, ivs[idx - 1][1]))
            if idx < len(ivs):
                branch_false.extend(ivs[idx:])

            if branch_true and branch_false and branch_true[-1][1] + 1 == branch_false[0][0]:
                branch_true[-1] = (branch_true[-1][0], branch_false[0][1])
                branch_true.extend(branch_false[1:])
                ivs = branch_true
            else:
                branch_true.extend(branch_false)
                ivs = branch_true
        else:
            idx = bisect.bisect_right(ivs, (y, pos_inf))
            if idx > 0:
                branch_false = ivs[:idx]
                if branch_false[-1][1] > y:
                    branch_false[-1] = (branch_false[-1][0], y)
            else:
                branch_false = []

            branch_true = []
            if op == "+":
                lim = y + x
                idx2 = bisect.bisect_right(ivs, (lim, pos_inf))
                if idx2 > 0 and ivs[idx2 - 1][1] > lim:
                    branch_true.append((y + 1, ivs[idx2 - 1][1] - x))
                for a, b in ivs[idx2:]:
                    branch_true.append((a - x, b - x))
            else:
                lim = x - y
                idx2 = bisect.bisect_left(ivs, (lim, neg_inf))
                for a, b in reversed(ivs[:idx2]):
                    lo = x - b
                    branch_true.append((lo if lo > y else y + 1, x - a))

            if branch_false and branch_true and branch_false[-1][1] + 1 == branch_true[0][0]:
                branch_false[-1] = (branch_false[-1][0], branch_true[0][1])
                branch_false.extend(branch_true[1:])
                ivs = branch_false
            else:
                branch_false.extend(branch_true)
                ivs = branch_false

    return sum(b - a + 1 for a, b in ivs)


def main():
    parser = argparse.ArgumentParser(description="AoC 2026 Day 11 Solution")
    parser.add_argument("input_file", nargs="?", default="input.txt", help="Input file path")
    args = parser.parse_args()

    instrs = read_input(Path(args.input_file))
    print(f"Part 1: {solve_part1(instrs)}")
    print(f"Part 2: {solve_part2(instrs)}")


if __name__ == "__main__":
    main()
