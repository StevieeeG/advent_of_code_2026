import argparse
import sys
from pathlib import Path
from typing import List


def read_input(file_path: Path) -> List[str]:
    """Reads damaged barcode strings from the input file."""
    if not file_path.exists():
        print(f"Error: {file_path} not found")
        sys.exit(1)
    return [line.strip() for line in file_path.read_text().splitlines() if line.strip()]


def min_instructions(barcode: str) -> int:
    """Finds the shortest repeating period matching all known colors in the barcode."""
    known = [(i, ch) for i, ch in enumerate(barcode) if ch != "?"]
    if len(known) <= 1:
        return 1
    n = len(barcode)
    for period in range(1, n + 1):
        seen = {}
        ok = True
        for i, ch in known:
            r = i % period
            prev = seen.get(r)
            if prev is None:
                seen[r] = ch
            elif prev != ch:
                ok = False
                break
        if ok:
            return period
    return n


def solve_part1(barcodes: List[str]) -> int:
    return sum(min_instructions(b) for b in barcodes)


def solve_part2(barcodes: List[str]) -> int:
    return min_instructions("".join(barcodes))


def main():
    parser = argparse.ArgumentParser(description="AoC 2026 Day 4 Solution")
    parser.add_argument("input_file", nargs="?", default="input.txt", help="Input file path")
    args = parser.parse_args()

    barcodes = read_input(Path(args.input_file))
    print(f"Part 1: {solve_part1(barcodes)}")
    print(f"Part 2: {solve_part2(barcodes)}")


if __name__ == "__main__":
    main()
