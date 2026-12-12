import argparse
import heapq
import sys
from collections import deque
from pathlib import Path
from typing import Dict, List, Optional, Tuple

# Doorway indices: N=0, S=1, W=2, E=3
N, S, W, E = 0, 1, 2, 3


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
    doors = (
        next((0, c) for c in range(cols) if grid[0][c] == "."),
        next((rows - 1, c) for c in range(cols) if grid[rows - 1][c] == "."),
        next((r, 0) for r in range(rows) if grid[r][0] == "."),
        next((r, cols - 1) for r in range(rows) if grid[r][cols - 1] == "."),
    )

    dists: Dict[Tuple[int, int], int] = {}
    # Exploit symmetry: only BFS from N, S, W (each finds paths to higher-indexed doors)
    for d1 in (N, S, W):
        sr, sc = doors[d1]
        q = deque([(sr, sc, 0)])
        seen = {(sr, sc): 0}
        while q:
            r, c, dist = q.popleft()
            nd = dist + 1
            if r > 0 and grid[r - 1][c] == "." and (r - 1, c) not in seen:
                seen[(r - 1, c)] = nd
                q.append((r - 1, c, nd))
            if r + 1 < rows and grid[r + 1][c] == "." and (r + 1, c) not in seen:
                seen[(r + 1, c)] = nd
                q.append((r + 1, c, nd))
            if c > 0 and grid[r][c - 1] == "." and (r, c - 1) not in seen:
                seen[(r, c - 1)] = nd
                q.append((r, c - 1, nd))
            if c + 1 < cols and grid[r][c + 1] == "." and (r, c + 1) not in seen:
                seen[(r, c + 1)] = nd
                q.append((r, c + 1, nd))
        for d2 in range(d1 + 1, 4):
            t = doors[d2]
            if t in seen:
                dists[(d1, d2)] = seen[t]
                dists[(d2, d1)] = seen[t]
    return dists


def build_fused_graphs(
    rooms: Dict[str, Tuple[List[str], List[str]]],
    mconns: Dict[str, Dict[Tuple[int, int], int]],
):
    """Builds a fused cell-interface graph once per room type.

    Each inter-cell wall opening is a single node; crossing a sub-room from doorway d1 to d2
    is one edge with weight (dist[d1, d2] + 1). Any path traversing m sub-rooms then sums to
    (exact_distance + 1), halving the vertex count and heap operations in Dijkstra.
    """
    pair_to_id: Dict[Tuple[str, int, int], int] = {}
    id_to_pair: List[Tuple[str, int, int]] = []
    for name in sorted(rooms):
        for d1, d2 in sorted(mconns[name]):
            if d1 < d2:
                pair_to_id[(name, d1, d2)] = len(id_to_pair)
                id_to_pair.append((name, d1, d2))

    ch_pairs: Dict[str, List[Tuple[int, int, int]]] = {}
    for ch in rooms:
        ch_pairs[ch] = [
            (d1, d2, pair_to_id[(ch, d1, d2)])
            for d1, d2 in mconns[ch]
            if d1 < d2
        ]

    room_graphs: Dict[str, Optional[Tuple[List[List[Tuple[int, int]]], Dict[int, int], List[int]]]] = {}
    for name, (rec, _) in rooms.items():
        active_doors = sorted({d for pair in mconns[name] for d in pair})
        if len(active_doors) < 2:
            room_graphs[name] = None
            continue

        k = len(rec)
        mid = k // 2
        base_v = (k + 1) * k
        total_ifaces = base_v + k * (k + 1)
        adj: List[List[Tuple[int, int]]] = [[] for _ in range(total_ifaces)]

        for r in range(k):
            row = rec[r]
            rk = r * k
            rk1 = rk + k
            vr = base_v + r * (k + 1)
            for c in range(k):
                pairs = ch_pairs[row[c]]
                if not pairs:
                    continue
                ifaces = (rk + c, rk1 + c, vr + c, vr + c + 1)
                for d1, d2, pid in pairs:
                    u = ifaces[d1]
                    v = ifaces[d2]
                    adj[u].append((v, pid))
                    adj[v].append((u, pid))

        omap = {
            N: mid,
            S: k * k + mid,
            W: base_v + mid * (k + 1),
            E: base_v + mid * (k + 1) + k,
        }
        room_graphs[name] = (adj, omap, active_doors)

    return pair_to_id, id_to_pair, room_graphs


def solve_part1(rooms: Dict[str, Tuple[List[str], List[str]]], expansions: int = 8) -> int:
    """Computes fewest steps from left column to right column after `expansions` recursive expansions."""
    mconns = {name: compute_mundane_distances(mun) for name, (_, mun) in rooms.items()}
    pair_to_id, id_to_pair, room_graphs = build_fused_graphs(rooms, mconns)
    cur_w = [mconns[name][(d1, d2)] for name, d1, d2 in id_to_pair]

    heappop = heapq.heappop
    heappush = heapq.heappush
    inf = 10**30
    active_rooms = [name for name, rg in room_graphs.items() if rg is not None]

    for level in range(expansions + 1):
        only_root = level == expansions
        w1 = [w + 1 if w < inf else inf for w in cur_w]
        nxt_w = [inf] * len(id_to_pair)
        targets = ("T",) if only_root else active_rooms

        for name in targets:
            edges, omap, active_doors = room_graphs[name]  # type: ignore[misc]
            n = len(edges)
            src_doors = (W,) if only_root else active_doors[:-1]

            for idx_i, d1 in enumerate(src_doors):
                tgt_doors = (E,) if only_root else active_doors[idx_i + 1 :]
                needed = {
                    omap[d2]: pair_to_id[(name, d1, d2)]
                    for d2 in tgt_doors
                    if (name, d1, d2) in pair_to_id
                }
                rem = len(needed)
                if rem == 0:
                    continue
                dist = [inf] * n
                s = omap[d1]
                dist[s] = 0
                pq = [(0, s)]
                while pq:
                    cd, u = heappop(pq)
                    if cd > dist[u]:
                        continue
                    if u in needed:
                        nxt_w[needed[u]] = cd - 1
                        rem -= 1
                        if rem == 0:
                            break
                    for v, pid in edges[u]:
                        ew = w1[pid]
                        if ew < inf:
                            nd = cd + ew
                            if nd < dist[v]:
                                dist[v] = nd
                                heappush(pq, (nd, v))
        cur_w = nxt_w

    return cur_w[pair_to_id[("T", W, E)]]


def main():
    parser = argparse.ArgumentParser(description="AoC 2026 Day 12 Solution")
    parser.add_argument("input_file", nargs="?", default="input.txt", help="Input file path")
    args = parser.parse_args()

    rooms = read_input(Path(args.input_file))
    print(f"Part 1: {solve_part1(rooms)}")


if __name__ == "__main__":
    main()
