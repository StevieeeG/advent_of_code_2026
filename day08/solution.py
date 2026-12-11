import argparse
import math
import sys
from pathlib import Path
from typing import Tuple


def read_input(file_path: Path) -> Tuple[str, int, int]:
    """Reads seed, password start (1-indexed), and password length."""
    if not file_path.exists():
        print(f"Error: {file_path} not found")
        sys.exit(1)
    seed = ""
    start = 0
    length = 0
    for line in file_path.read_text().splitlines():
        line = line.strip()
        if line.startswith("Seed:"):
            seed = line.split(":", 1)[1].strip()
        elif line.startswith("Password start:"):
            start = int(line.split(":", 1)[1].strip())
        elif line.startswith("Password length:"):
            length = int(line.split(":", 1)[1].strip())
    return seed, start, length


def char_at(seed: str, idx: int) -> str:
    """Returns the 0-indexed character at position `idx` in O(log log idx) steps."""
    l0 = len(seed)
    while idx >= l0:
        d = idx - l0
        # Find unique n >= 1 such that n*(n-1)//2 <= d < n*(n+1)//2
        n = math.isqrt(2 * d) + 1
        while n * (n - 1) // 2 > d:
            n -= 1
        while n * (n + 1) // 2 <= d:
            n += 1
        k = d - n * (n - 1) // 2
        idx = 2 * n - 2 - k
    return seed[idx]


def solve(seed: str, start: int, length: int) -> str:
    return "".join(char_at(seed, start - 1 + i) for i in range(length))


def solve_part1(seed: str, start: int, length: int) -> str:
    return solve(seed, start, length)


def solve_part2(seed: str, start: int, length: int) -> str:
    return solve(seed, start + 100_000_000_000_000, length)


def main():
    parser = argparse.ArgumentParser(description="AoC 2026 Day 8 Solution")
    parser.add_argument("input_file", nargs="?", default="input.txt", help="Input file path")
    args = parser.parse_args()

    seed, start, length = read_input(Path(args.input_file))
    print(f"Part 1: {solve_part1(seed, start, length)}")
    print(f"Part 2: {solve_part2(seed, start, length)}")


if __name__ == "__main__":
    main()
