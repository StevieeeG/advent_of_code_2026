import argparse
import math
import sys
from collections import defaultdict, deque
from pathlib import Path
from typing import Dict, List, Set, Tuple


def read_input(file_path: Path) -> Dict[int, Set[int]]:
    """Reads undirected wire connections between lights."""
    if not file_path.exists():
        print(f"Error: {file_path} not found")
        sys.exit(1)
    adj: Dict[int, Set[int]] = defaultdict(set)
    for line in file_path.read_text().splitlines():
        line = line.strip()
        if not line:
            continue
        left, right = line.split("-")
        u = int(left)
        for v_str in right.split(","):
            v = int(v_str)
            adj[u].add(v)
            adj[v].add(u)
    return adj


def reconstruct_grid(adj: Dict[int, Set[int]]) -> Dict[int, Tuple[int, int]]:
    """Reconstructs canonical (r, c) coordinates for a K x K square grid graph."""
    n = len(adj)
    k = math.isqrt(n)
    assert k * k == n, f"Expected square grid, got {n} nodes"

    corners = [u for u, nbrs in adj.items() if len(nbrs) == 2]
    assert len(corners) == 4

    grid: List[List[int]] = [[-1] * k for _ in range(k)]
    visited: Set[int] = set()

    c0 = corners[0]
    n0, n1 = sorted(adj[c0])
    grid[0][0] = c0
    grid[0][1] = n0
    grid[1][0] = n1
    visited.update((c0, n0, n1))

    # Fill top row (all boundary nodes have degree <= 3)
    for c in range(2, k):
        prev = grid[0][c - 1]
        cands = [v for v in adj[prev] if v not in visited and len(adj[v]) <= 3]
        assert len(cands) == 1
        grid[0][c] = cands[0]
        visited.add(cands[0])

    # Fill remaining rows
    for r in range(1, k):
        if r > 1:
            prev_up = grid[r - 1][0]
            cands = [v for v in adj[prev_up] if v not in visited and len(adj[v]) <= 3]
            assert len(cands) == 1
            grid[r][0] = cands[0]
            visited.add(cands[0])
        for c in range(1, k):
            up = grid[r - 1][c]
            left = grid[r][c - 1]
            cands = [v for v in (adj[up] & adj[left]) if v not in visited]
            assert len(cands) == 1
            grid[r][c] = cands[0]
            visited.add(cands[0])

    coords: Dict[int, Tuple[int, int]] = {}
    for r in range(k):
        for c in range(k):
            coords[grid[r][c]] = (r, c)
    return coords


def solve_part1(adj: Dict[int, Set[int]]) -> int:
    """Finds the center light of the square grid via multi-source BFS from the boundary."""
    dist: Dict[int, int] = {}
    queue: deque[int] = deque()
    for node, neighbors in adj.items():
        if len(neighbors) < 4:
            dist[node] = 0
            queue.append(node)

    farthest_node = -1
    max_dist = -1
    while queue:
        u = queue.popleft()
        d = dist[u]
        if d > max_dist:
            max_dist = d
            farthest_node = u
        for v in adj[u]:
            if v not in dist:
                dist[v] = d + 1
                queue.append(v)

    return farthest_node


def solve_part2(
    adj: Dict[int, Set[int]],
    anchors: Dict[int, Tuple[int, int]] | None = None,
    target_id: int = 2026,
) -> str:
    """Orients the reconstructed grid using 3 anchor lights and returns target coordinates."""
    if anchors is None:
        anchors = {1: (47, 30), 2: (29, 59), 3: (56, 35)}

    local = reconstruct_grid(adj)
    transforms = [
        lambda r, c: (r, c),
        lambda r, c: (r, -c),
        lambda r, c: (-r, c),
        lambda r, c: (-r, -c),
        lambda r, c: (c, r),
        lambda r, c: (c, -r),
        lambda r, c: (-c, r),
        lambda r, c: (-c, -r),
    ]

    anchor_items = list(anchors.items())
    first_id, (fx, fy) = anchor_items[0]
    fr, fc = local[first_id]

    for tf in transforms:
        u0, v0 = tf(fr, fc)
        tx, ty = fx - u0, fy - v0
        if all(
            (tf(*local[aid])[0] + tx, tf(*local[aid])[1] + ty) == target_xy
            for aid, target_xy in anchor_items[1:]
        ):
            tu, tv = tf(*local[target_id])
            return f"{tu + tx},{tv + ty}"

    raise ValueError("No valid grid orientation matched all anchors")


def main():
    parser = argparse.ArgumentParser(description="AoC 2026 Day 6 Solution")
    parser.add_argument("input_file", nargs="?", default="input.txt", help="Input file path")
    args = parser.parse_args()

    adj = read_input(Path(args.input_file))
    print(f"Part 1: {solve_part1(adj)}")
    if 2026 in adj:
        print(f"Part 2: {solve_part2(adj)}")


if __name__ == "__main__":
    main()
