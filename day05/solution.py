import argparse
import re
import sys
from collections import deque
from pathlib import Path
from typing import Callable, List


def read_input(file_path: Path) -> List[str]:
    """Reads fancy microwave button tokens from the input file."""
    if not file_path.exists():
        print(f"Error: {file_path} not found")
        sys.exit(1)
    return re.findall(r"\[([^\]]+)\]", file_path.read_text())


def make_button_fn(token: str) -> Callable[[int], int]:
    if token == "oct":
        return lambda x: int(oct(x)[2:])
    if token == "bksp":
        return lambda x: x // 10
    if "->" in token:
        a, b = token.split("->", 1)
        return lambda x, a=a, b=b: int(str(x).replace(a, b))
    if token.startswith("*"):
        factor = int(token[1:])
        return lambda x, f=factor: x * f
    if token.startswith("/"):
        divisor = int(token[1:])
        return lambda x, d=divisor: x // d
    suffix = token
    return lambda x, s=suffix: int(str(x) + s)


def solve_part1(tokens: List[str], max_presses: int = 3) -> int:
    buttons = [make_button_fn(t) for t in tokens]
    visited = {0}
    frontier = {0}
    for _ in range(max_presses):
        next_frontier = set()
        for val in frontier:
            for fn in buttons:
                nxt = fn(val)
                if nxt not in visited:
                    visited.add(nxt)
                    next_frontier.add(nxt)
        frontier = next_frontier
    return sum(visited)


def solve_part2(tokens: List[str], max_val: int = 9999) -> int:
    buttons = [make_button_fn(t) for t in tokens]
    visited = {0}
    queue = deque([0])
    while queue:
        val = queue.popleft()
        for fn in buttons:
            nxt = fn(val)
            if nxt <= max_val and nxt not in visited:
                visited.add(nxt)
                queue.append(nxt)
    return sum(visited)


def main():
    parser = argparse.ArgumentParser(description="AoC 2026 Day 5 Solution")
    parser.add_argument("input_file", nargs="?", default="input.txt", help="Input file path")
    args = parser.parse_args()

    tokens = read_input(Path(args.input_file))
    print(f"Part 1: {solve_part1(tokens)}")
    print(f"Part 2: {solve_part2(tokens)}")


if __name__ == "__main__":
    main()
