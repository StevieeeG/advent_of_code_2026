import argparse
import math
import sys
from collections import Counter
from pathlib import Path
from typing import List, Tuple


def read_input(file_path: Path) -> List[int]:
    """Reads integer container IDs from the input file."""
    if not file_path.exists():
        print(f"Error: {file_path} not found")
        sys.exit(1)
    return [int(line.strip()) for line in file_path.read_text().splitlines() if line.strip()]


def solve(ids: List[int]) -> Tuple[int, int]:
    """Solves Day 1 Part 1 (3 most common) and Part 2 (3 least common)."""
    ordered = Counter(ids).most_common()
    part1 = math.prod(item_id for item_id, _ in ordered[:3])
    part2 = math.prod(item_id for item_id, _ in ordered[-3:])
    return part1, part2


def main():
    parser = argparse.ArgumentParser(description="AoC 2026 Day 1 Solution")
    parser.add_argument("input_file", nargs="?", default="input.txt", help="Input file path")
    args = parser.parse_args()

    ids = read_input(Path(args.input_file))
    p1, p2 = solve(ids)
    print(f"Part 1: {p1}")
    print(f"Part 2: {p2}")


if __name__ == "__main__":
    main()
