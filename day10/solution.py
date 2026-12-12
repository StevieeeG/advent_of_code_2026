import argparse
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
                edge_count = 0
                for i, (cr, cc) in enumerate(cells):
                    for d, (dr, dc) in enumerate(DIRS):
                        nxt = cid.get((cr + dr, cc + dc), i)
                        trans[d][i] = nxt
                        if nxt != i:
                            edge_count += 1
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

                is_tree = (edge_count // 2) == (n - 1)
                mazes.append((n, start, goal, trans, dist1, is_tree))
    return mazes


def prep_tree_main_path(n: int, start: int, goal: int, trans: List[List[int]]) -> Tuple[List[int], List[int]]:
    """Extracts main path directions (goal->start) and nearest main-path ancestor index per node."""
    radj: List[List[Tuple[int, int]]] = [[] for _ in range(n)]
    for u in range(n):
        for d in range(4):
            v = trans[d][u]
            if v != u:
                radj[v].append((u, d))
    parent = [-1] * n
    pdir = [-1] * n
    parent[goal] = goal
    q = deque([goal])
    while q:
        v = q.popleft()
        for u, d in radj[v]:
            if parent[u] == -1:
                parent[u] = v
                pdir[u] = d
                q.append(u)

    path_nodes = []
    path_dirs = []
    cur = start
    while cur != goal:
        path_nodes.append(cur)
        path_dirs.append(pdir[cur])
        cur = parent[cur]
    path_nodes.append(goal)
    path_nodes.reverse()
    path_dirs.reverse()

    anc_idx = [-1] * n
    for i, node in enumerate(path_nodes):
        anc_idx[node] = i
    q2 = deque(path_nodes)
    while q2:
        v = q2.popleft()
        ai = anc_idx[v]
        for u, _ in radj[v]:
            if anc_idx[u] == -1:
                anc_idx[u] = ai
                q2.append(u)
    return path_dirs, anc_idx


def build_bitparallel_lcs(pd0: List[int], pd1: List[int]) -> Tuple[List[int], List[int]]:
    """Precomputes bit-parallel LCS masks so LCS(i, j) = (S_masks[i] & j_masks[j]).bit_count()."""
    l1 = len(pd1)
    pm = [0, 0, 0, 0]
    for j, ch in enumerate(pd1):
        pm[ch] |= 1 << j
    full_mask = (1 << l1) - 1
    s_masks = [0] * (len(pd0) + 1)
    s_val = 0
    for i, ch in enumerate(pd0, 1):
        u = s_val | pm[ch]
        v = (s_val << 1) | 1
        s_val = u & ~(u - v) & full_mask
        s_masks[i] = s_val
    j_masks = [(1 << j) - 1 for j in range(l1 + 1)]
    return s_masks, j_masks


def precompute_pair_dist(m1, m2) -> List[int]:
    """Exact reverse BFS distance table for two robots moving simultaneously."""
    n1, _, g1, t1, _, _ = m1
    n2, _, g2, t2, _, _ = m2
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
    return sum(dist1[start] for _, start, _, _, dist1, _ in mazes)


def solve_region_part2_pair(m0, m1) -> int:
    """Bucketed A* for a 2-robot region using bit-parallel SCS lower bound on tree mazes."""
    n0, s0, g0, t0, d0, tree0 = m0
    n1, s1, g1, t1, d1, tree1 = m1
    start = s0 * n1 + s1
    goal = g0 * n1 + g1
    if start == goal:
        return 0

    use_scs = tree0 and tree1
    if use_scs:
        pd0, anc0 = prep_tree_main_path(n0, s0, g0, t0)
        pd1, anc1 = prep_tree_main_path(n1, s1, g1, t1)
        s_masks, j_masks = build_bitparallel_lcs(pd0, pd1)

        def heuristic(u0: int, u1: int) -> int:
            i = anc0[u0]
            j = anc1[u1]
            v = i + j - (s_masks[i] & j_masks[j]).bit_count()
            a = d0[u0]
            if a > v:
                v = a
            b = d1[u1]
            if b > v:
                v = b
            return v
    else:
        def heuristic(u0: int, u1: int) -> int:
            a = d0[u0]
            b = d1[u1]
            return a if a >= b else b

    best_g = {start: 0}
    h0 = heuristic(s0, s1)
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
        if g + heuristic(u0, u1) != f:
            continue
        if state == goal:
            return g
        ng = g + 1
        for nt0, nt1 in ((t0_0, t1_0), (t0_1, t1_1), (t0_2, t1_2), (t0_3, t1_3)):
            v0 = nt0[u0]
            v1 = nt1[u1]
            nxt = v0 * n1 + v1
            if ng < best_g.get(nxt, 10**9):
                best_g[nxt] = ng
                nf = ng + heuristic(v0, v1)
                while nf >= len(buckets):
                    buckets.append([])
                buckets[nf].append(nxt)


def solve_region_part2(mazes) -> int:
    """Finds shortest broadcast sequence using bucketed A* with pairwise PDB / SCS heuristics."""
    k = len(mazes)
    if k == 1:
        _, start, _, _, dist1, _ = mazes[0]
        return dist1[start]
    if k == 2:
        return solve_region_part2_pair(mazes[0], mazes[1])

    starts = tuple(m[1] for m in mazes)
    goals = tuple(m[2] for m in mazes)
    trans = [m[3] for m in mazes]
    dist1 = [m[4] for m in mazes]
    ns = [m[0] for m in mazes]

    if max(ns) <= 40:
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
    else:
        # Use fast bit-parallel pairwise SCS heuristic for larger tree sub-mazes
        paths_anc = [prep_tree_main_path(m[0], m[1], m[2], m[3]) for m in mazes]
        scs_pairs = []
        for i in range(k):
            for j in range(i + 1, k):
                sm, jm = build_bitparallel_lcs(paths_anc[i][0], paths_anc[j][0])
                scs_pairs.append((i, j, paths_anc[i][1], paths_anc[j][1], sm, jm))

        def heuristic(state: Tuple[int, ...]) -> int:
            val = 0
            for i in range(k):
                d = dist1[i][state[i]]
                if d > val:
                    val = d
            for i, j, ai, aj, sm, jm in scs_pairs:
                pi = ai[state[i]]
                pj = aj[state[j]]
                d = pi + pj - (sm[pi] & jm[pj]).bit_count()
                if d > val:
                    val = d
            return val

    h0 = heuristic(starts)
    buckets: List[List[Tuple[int, ...]]] = [[] for _ in range(h0 + 1)]
    buckets[h0].append(starts)
    best_g = {starts: 0}
    f = h0
    while True:
        while not buckets[f]:
            f += 1
        state = buckets[f].pop()
        g = best_g[state]
        if g + heuristic(state) != f:
            continue
        if state == goals:
            return g
        ng = g + 1
        for d in range(4):
            nxt = tuple(trans[i][d][state[i]] for i in range(k))
            if nxt != state and ng < best_g.get(nxt, 10**9):
                best_g[nxt] = ng
                nf = ng + heuristic(nxt)
                while nf >= len(buckets):
                    buckets.append([])
                buckets[nf].append(nxt)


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
