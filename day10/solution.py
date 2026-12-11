import argparse
import heapq
import math
import sys
from collections import deque
from pathlib import Path
from typing import List, Tuple

DIRS = ((-1, 0), (1, 0), (0, -1), (0, 1))


def read_input(file_path: Path) -> List[List[str]]:
    """Reads blank-line-separated maze regions."""
    if not file_path.exists():
        print(f"Error: {file_path} not found")
        sys.exit(1)
    raw = file_path.read_text().strip()
    return [block.splitlines() for block in raw.split("\n\n") if block.strip()]


def extract_submazes(grid: List[str]):
    """Extracts each robot's isolated sub-maze with transition tables and shortest distances."""
    rows = len(grid)
    cols = len(grid[0])
    seen = set()
    mazes = []

    for r in range(rows):
        for c in range(cols):
            if grid[r][c] != "#" and (r, c) not in seen:
                cells: List[Tuple[int, int]] = []
                q = deque([(r, c)])
                seen.add((r, c))
                while q:
                    cr, cc = q.popleft()
                    cells.append((cr, cc))
                    for dr, dc in DIRS:
                        nr, nc = cr + dr, cc + dc
                        if 0 <= nr < rows and 0 <= nc < cols and grid[nr][nc] != "#" and (nr, nc) not in seen:
                            seen.add((nr, nc))
                            q.append((nr, nc))

                cid = {pos: i for i, pos in enumerate(cells)}
                n = len(cells)
                start = next(cid[p] for p in cells if grid[p[0]][p[1]] == "@")
                goal = next(cid[p] for p in cells if grid[p[0]][p[1]] == "S")

                trans = [[0] * n for _ in range(4)]
                radj: List[List[int]] = [[] for _ in range(n)]
                for i, (cr, cc) in enumerate(cells):
                    for d, (dr, dc) in enumerate(DIRS):
                        nxt = cid.get((cr + dr, cc + dc), i)
                        trans[d][i] = nxt
                        radj[nxt].append(i)

                dist1 = [-1] * n
                dist1[goal] = 0
                q2 = deque([goal])
                while q2:
                    u = q2.popleft()
                    nd = dist1[u] + 1
                    for prev in radj[u]:
                        if dist1[prev] == -1:
                            dist1[prev] = nd
                            q2.append(prev)

                mazes.append((n, start, goal, trans, dist1))
    return mazes


def precompute_pair_dist(m1, m2) -> List[int]:
    """Exact reverse BFS distance table for two robots moving simultaneously."""
    n1, _, g1, t1, _ = m1
    n2, _, g2, t2, _ = m2
    total = n1 * n2
    radj: List[List[int]] = [[] for _ in range(total)]
    for u1 in range(n1):
        base1 = u1 * n2
        for u2 in range(n2):
            src = base1 + u2
            for d in range(4):
                dst = t1[d][u1] * n2 + t2[d][u2]
                if dst != src:
                    radj[dst].append(src)
    dist = [-1] * total
    goal = g1 * n2 + g2
    dist[goal] = 0
    q = deque([goal])
    while q:
        u = q.popleft()
        nd = dist[u] + 1
        for prev in radj[u]:
            if dist[prev] == -1:
                dist[prev] = nd
                q.append(prev)
    return dist


def solve_region_part1(mazes) -> int:
    return sum(dist1[start] for _, start, _, _, dist1 in mazes)


def solve_region_part2_pair(m0, m1) -> int:
    """Fast integer-packed bucketed A* for a 2-robot region."""
    n0, s0, g0, t0, d0 = m0
    n1, s1, g1, t1, d1 = m1
    total = n0 * n1
    start = s0 * n1 + s1
    goal = g0 * n1 + g1
    if start == goal:
        return 0

    best_g = [-1] * total
    best_g[start] = 0
    h0 = d0[s0] if d0[s0] >= d1[s1] else d1[s1]
    buckets: List[List[int]] = [[] for _ in range(h0 + 1)]
    buckets[h0].append(start)

    t0_0, t0_1, t0_2, t0_3 = t0
    t1_0, t1_1, t1_2, t1_3 = t1
    f = h0
    while True:
        while not buckets[f]:
            f += 1
        state = buckets[f].pop()
        g = best_g[state]
        u0, u1 = divmod(state, n1)
        h_cur = d0[u0] if d0[u0] >= d1[u1] else d1[u1]
        if g + h_cur != f:
            continue
        if state == goal:
            return g
        ng = g + 1
        for nt0, nt1 in ((t0_0, t1_0), (t0_1, t1_1), (t0_2, t1_2), (t0_3, t1_3)):
            v0 = nt0[u0]
            v1 = nt1[u1]
            nxt = v0 * n1 + v1
            if best_g[nxt] == -1 or ng < best_g[nxt]:
                best_g[nxt] = ng
                hv = d0[v0] if d0[v0] >= d1[v1] else d1[v1]
                nf = ng + hv
                while nf >= len(buckets):
                    buckets.append([])
                buckets[nf].append(nxt)


def solve_region_part2(mazes) -> int:
    """Finds shortest broadcast sequence using A* with exact pairwise pattern-database heuristic."""
    k = len(mazes)
    if k == 1:
        _, start, _, _, dist1 = mazes[0]
        return dist1[start]
    if k == 2:
        return solve_region_part2_pair(mazes[0], mazes[1])

    starts = tuple(m[1] for m in mazes)
    goals = tuple(m[2] for m in mazes)
    trans = [m[3] for m in mazes]
    ns = [m[0] for m in mazes]

    pairs = []
    for i in range(k):
        for j in range(i + 1, k):
            pairs.append((i, j, ns[j], precompute_pair_dist(mazes[i], mazes[j])))

    def heuristic(state: Tuple[int, ...]) -> int:
        val = 0
        for i, j, nj, pd in pairs:
            d = pd[state[i] * nj + state[j]]
            if d > val:
                val = d
        return val

    pq = [(heuristic(starts), 0, starts)]
    best_g = {starts: 0}
    while pq:
        _, g, state = heapq.heappop(pq)
        if g > best_g[state]:
            continue
        if state == goals:
            return g
        ng = g + 1
        for d in range(4):
            nxt = tuple(trans[i][d][state[i]] for i in range(k))
            if nxt != state and ng < best_g.get(nxt, 10**9):
                best_g[nxt] = ng
                heapq.heappush(pq, (ng + heuristic(nxt), ng, nxt))

    raise RuntimeError("No broadcast solution found")


def solve(regions: List[List[str]]) -> Tuple[int, int]:
    all_mazes = [extract_submazes(reg) for reg in regions]
    part1 = math.prod(solve_region_part1(m) for m in all_mazes)
    part2 = math.prod(solve_region_part2(m) for m in all_mazes)
    return part1, part2


def main():
    parser = argparse.ArgumentParser(description="AoC 2026 Day 10 Solution")
    parser.add_argument("input_file", nargs="?", default="input.txt", help="Input file path")
    args = parser.parse_args()

    regions = read_input(Path(args.input_file))
    p1, p2 = solve(regions)
    print(f"Part 1: {p1}")
    print(f"Part 2: {p2}")


if __name__ == "__main__":
    main()
