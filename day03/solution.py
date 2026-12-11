import argparse
import sys
from pathlib import Path
from typing import List, Tuple


def read_input(file_path: Path) -> List[str]:
    """Reads the tree map grid from the input file."""
    if not file_path.exists():
        print(f"Error: {file_path} not found")
        sys.exit(1)
    return [line.strip() for line in file_path.read_text().splitlines() if line.strip()]


def build_masks(grid: List[str]) -> Tuple[List[int], int]:
    masks = []
    width = len(grid[0]) if grid else 0
    for line in grid:
        mask = 0
        for c, ch in enumerate(line):
            if ch == "#":
                mask |= 1 << c
        masks.append(mask)
    return masks, width


def solve_part1(grid: List[str]) -> int:
    """Counts grid-aligned squares with '#' at all four corners."""
    masks, _ = build_masks(grid)
    rows = len(masks)
    total = 0
    for r1 in range(rows):
        m1 = masks[r1]
        if not m1:
            continue
        for r2 in range(r1 + 1, rows):
            common = m1 & masks[r2]
            if common:
                side = r2 - r1
                total += (common & (common >> side)).bit_count()
    return total


def solve_part2(grid: List[str]) -> int:
    """Counts all squares (including rotated) with '#' at all four corners.

    Each square has a unique clockwise edge vector (dr, dc) with dr >= 0, dc > 0.
    The four vertices from P0 = (r0, c0) are:
      P0 = (r0, c0)
      P1 = (r0 + dr, c0 + dc)
      P2 = (r0 + dr + dc, c0 + dc - dr)
      P3 = (r0 + dc, c0 - dr)
    """
    masks, cols = build_masks(grid)
    rows = len(masks)
    max_span = min(rows, cols)
    total = 0

    for dr in range(max_span):
        for dc in range(1, max_span - dr):
            span = dr + dc
            diff = dc - dr
            # Valid c0 satisfies dr <= c0 < cols - dc; the shifts naturally keep
            # all four masks aligned on c0 (since masks[r] has bits only in 0..cols-1).
            for r0 in range(rows - span):
                m = masks[r0] & (masks[r0 + dr] >> dc)
                if not m:
                    continue
                m &= masks[r0 + dc] << dr
                if not m:
                    continue
                if diff >= 0:
                    m &= masks[r0 + span] >> diff
                else:
                    m &= masks[r0 + span] << (-diff)
                if m:
                    total += m.bit_count()
    return total


def main():
    parser = argparse.ArgumentParser(description="AoC 2026 Day 3 Solution")
    parser.add_argument("input_file", nargs="?", default="input.txt", help="Input file path")
    args = parser.parse_args()

    grid = read_input(Path(args.input_file))
    print(f"Part 1: {solve_part1(grid)}")
    print(f"Part 2: {solve_part2(grid)}")


if __name__ == "__main__":
    main()
