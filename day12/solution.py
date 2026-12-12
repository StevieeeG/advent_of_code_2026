import argparse
import heapq
import sys
from collections import deque
from pathlib import Path
from typing import Dict, List, Tuple

# Doorway indices: N=0, S=1, W=2, E=3
N, S, W, E = 0, 1, 2, 3
DOOR_DIRS = (N, S, W, E)


def read_input(file_path: Path) -> Dict[str, Tuple[List[str], List[str]]]:
    """Parses room definitions into {name: (recursive_grid, mundane_grid)}."""
    if not file_path.exists():
        print(f"Error: {file_path} not found")
        sys.exit(1)
    raw = file_path.read_text().strip()
    rooms: Dict[str, Tuple[List[str], List[str]]] = {}
    for block in raw.split('Room "')[1:]:
        name = block[0]
        body = block[3:].strip()
        sections = [sec.strip().splitlines() for sec in body.split("\n\n") if sec.strip()]
        rooms[name] = (sections[0], sections[1])
    return rooms


def compute_mundane_distances(grid: List[str]) -> Dict[Tuple[int, int], int]:
    """Computes shortest path distances between the 4 outer doorways of a mundane room."""
    rows = len(grid)
    cols = len(grid[0])
    doors = {
        N: next((0, c) for c in range(cols) if grid[0][c] == "."),
        S: next((rows - 1, c) for c in range(cols) if grid[rows - 1][c] == "."),
        W: next((r, 0) for r in range(rows) if grid[r][0] == "."),
        E: next((r, cols - 1) for r in range(rows) if grid[r][cols - 1] == "."),
    }

    dists: Dict[Tuple[int, int], int] = {}
    for d1, start in doors.items():
        q = deque([(start[0], start[1], 0)])
        seen = {start: 0}
        while q:
            r, c, dist = q.popleft()
            for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nr, nc = r + dr, c + dc
                if 0 <= nr < rows and 0 <= nc < cols and grid[nr][nc] == "." and (nr, nc) not in seen:
                    seen[(nr, nc)] = dist + 1
                    q.append((nr, nc, dist + 1))
        for d2, target in doors.items():
            if d1 != d2 and target in seen:
                dists[(d1, d2)] = seen[target]
    return dists


def expand_level(
    rooms: Dict[str, Tuple[List[str], List[str]]],
    prev_dists: Dict[str, Dict[Tuple[int, int], int]],
    only_root: bool = False,
) -> Dict[str, Dict[Tuple[int, int], int]]:
    """Computes doorway-to-doorway shortest paths for one recursive expansion level."""
    # Pre-index adjacency per room type for fast inner loop: adj[room][d1] = [(d2, w), ...]
    room_adj: Dict[str, Tuple[List[Tuple[int, int]], ...]] = {}
    for name, dmap in prev_dists.items():
        lists: Tuple[List[Tuple[int, int]], ...] = ([], [], [], [])
        for (u, v), w in dmap.items():
            lists[u].append((v, w))
        room_adj[name] = lists

    next_dists: Dict[str, Dict[Tuple[int, int], int]] = {}
    targets = ["T"] if only_root else list(rooms.keys())

    for name in targets:
        rec = rooms[name][0]
        k = len(rec)
        mid = k // 2
        grid_adj = [[room_adj[ch] for ch in row] for row in rec]

        # Outer center doorways: (r, c, side)
        outer = {
            N: (0, mid, N),
            S: (k - 1, mid, S),
            W: (mid, 0, W),
            E: (mid, k - 1, E),
        }
        outer_id = {d: ((r * k + c) << 2) | s for d, (r, c, s) in outer.items()}
        num_nodes = k * k * 4
        inf = 10**30

        res: Dict[Tuple[int, int], int] = {}
        # Only need to run Dijkstra from doors that have at least one connection at this position
        source_doors = (W,) if only_root else DOOR_DIRS
        for d1 in source_doors:
            src = outer_id[d1]
            sr, sc, ss = outer[d1]
            if not grid_adj[sr][sc][ss]:
                continue
            dist = [inf] * num_nodes
            dist[src] = 0
            pq = [(0, src)]
            while pq:
                cur_d, u = heapq.heappop(pq)
                if cur_d > dist[u]:
                    continue
                cell = u >> 2
                side = u & 3
                r, c = divmod(cell, k)
                # Internal transitions across sub-room
                for nside, w in grid_adj[r][c][side]:
                    v = (cell << 2) | nside
                    nd = cur_d + w
                    if nd < dist[v]:
                        dist[v] = nd
                        heapq.heappush(pq, (nd, v))
                # External step (cost 1) to adjacent sub-room
                if side == N and r > 0:
                    v = (((cell - k) << 2) | S)
                elif side == S and r + 1 < k:
                    v = (((cell + k) << 2) | N)
                elif side == W and c > 0:
                    v = (((cell - 1) << 2) | E)
                elif side == E and c + 1 < k:
                    v = (((cell + 1) << 2) | W)
                else:
                    continue
                nd = cur_d + 1
                if nd < dist[v]:
                    dist[v] = nd
                    heapq.heappush(pq, (nd, v))

            for d2 in DOOR_DIRS:
                if d2 != d1:
                    val = dist[outer_id[d2]]
                    if val < inf:
                        res[(d1, d2)] = val
        next_dists[name] = res
    return next_dists


def solve_part1(rooms: Dict[str, Tuple[List[str], List[str]]], expansions: int = 8) -> int:
    """Computes fewest steps from left column to right column after `expansions` recursive expansions."""
    dists = {name: compute_mundane_distances(mun) for name, (_, mun) in rooms.items()}
    # 0 expansions = 1 level above mundane; `expansions` expansions = `expansions + 1` levels above mundane
    for step in range(expansions):
        dists = expand_level(rooms, dists, only_root=False)
    dists = expand_level(rooms, dists, only_root=True)
    return dists["T"][(W, E)]


def main():
    parser = argparse.ArgumentParser(description="AoC 2026 Day 12 Solution")
    parser.add_argument("input_file", nargs="?", default="input.txt", help="Input file path")
    args = parser.parse_args()

    rooms = read_input(Path(args.input_file))
    print(f"Part 1: {solve_part1(rooms)}")


if __name__ == "__main__":
    main()
