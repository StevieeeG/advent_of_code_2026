import argparse
import sys
from collections import Counter
from pathlib import Path

COLORS = {"r": 0, "o": 1, "y": 2, "g": 3, "b": 4, "v": 5}


def read_input(file_path: Path) -> str:
    """Reads the robot program string from the input file."""
    if not file_path.exists():
        print(f"Error: {file_path} not found")
        sys.exit(1)
    return file_path.read_text().strip()


def solve_part1(program: str) -> int:
    """Calculates total distance starting at red ('r') moving forward to each color."""
    pos = 0
    total = 0
    for ch in program:
        target = COLORS[ch]
        step = ((target - pos - 1) % 6) + 1
        total += step
        pos = target
    return total


def solve_part2(program: str) -> int:
    """Rearranges the program greedily so each move travels the maximum possible distance."""
    counts = Counter(COLORS[ch] for ch in program)
    pos = 0
    total = 0
    while counts:
        # Check distances 6, 5, 4, 3, 2, 1 in descending order
        for dist in range(6, 0, -1):
            target = (pos + dist) % 6
            if target in counts:
                cnt = counts.pop(target)
                # First move travels `dist`, remaining `cnt - 1` moves travel 6 each
                total += dist + 6 * (cnt - 1)
                pos = target
                break
    return total


def main():
    parser = argparse.ArgumentParser(description="AoC 2026 Day 2 Solution")
    parser.add_argument("input_file", nargs="?", default="input.txt", help="Input file path")
    args = parser.parse_args()

    program = read_input(Path(args.input_file))
    print(f"Part 1: {solve_part1(program)}")
    print(f"Part 2: {solve_part2(program)}")


if __name__ == "__main__":
    main()
