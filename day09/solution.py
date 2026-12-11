import argparse
import sys
from collections import deque
from pathlib import Path
from typing import List, Optional, Tuple

# Direction bitmasks: N=1, S=2, W=4, E=8
N, S, W, E = 1, 2, 4, 8
DIRS = (
    (N, -1, 0, S),
    (S, 1, 0, N),
    (W, 0, -1, E),
    (E, 0, 1, W),
)

CHAR_TO_MASK = {
    "|": N | S,
    "-": W | E,
    "F": S | E,
    "7": S | W,
    "L": N | E,
    "J": N | W,
}
MASK_TO_CHAR = {v: k for k, v in CHAR_TO_MASK.items()}
PRINT_TIME = {
    "|": 2,
    "-": 3,
    "F": 5,
    "7": 7,
    "L": 11,
    "J": 13,
}


def read_input(file_path: Path) -> List[str]:
    """Reads the mainboard grid from the input file."""
    if not file_path.exists():
        print(f"Error: {file_path} not found")
        sys.exit(1)
    return [line.strip() for line in file_path.read_text().splitlines() if line.strip()]


def compute_print_time(board: List[str]) -> int:
    total = 0
    for r, row in enumerate(board):
        for c, ch in enumerate(row):
            if ch in PRINT_TIME:
                total += PRINT_TIME[ch] * (1 + r + 1000 * c)
    return total


def deduce_board(grid: List[str]) -> List[str]:
    """Deduces locally forced trace tiles via edge constraint propagation (Part 1)."""
    rows = len(grid)
    cols = len(grid[0])

    conn = [[0] * cols for _ in range(rows)]
    block = [[0] * cols for _ in range(rows)]
    is_obs = [[grid[r][c] == "#" for c in range(cols)] for r in range(rows)]

    queue: deque[Tuple[int, int]] = deque()
    in_queue = [[False] * cols for _ in range(rows)]

    def enqueue(r: int, c: int):
        if 0 <= r < rows and 0 <= c < cols and not is_obs[r][c] and not in_queue[r][c]:
            in_queue[r][c] = True
            queue.append((r, c))

    def set_edge(r: int, c: int, dbit: int, dr: int, dc: int, opp: int, connected: bool):
        arr = conn if connected else block
        if not (arr[r][c] & dbit):
            arr[r][c] |= dbit
            enqueue(r, c)
        nr, nc = r + dr, c + dc
        if 0 <= nr < rows and 0 <= nc < cols and not is_obs[nr][nc]:
            if not (arr[nr][nc] & opp):
                arr[nr][nc] |= opp
                enqueue(nr, nc)

    for r in range(rows):
        for c in range(cols):
            ch = grid[r][c]
            if ch == "#":
                for dbit, dr, dc, opp in DIRS:
                    nr, nc = r + dr, c + dc
                    if 0 <= nr < rows and 0 <= nc < cols and not is_obs[nr][nc]:
                        if not (block[nr][nc] & opp):
                            block[nr][nc] |= opp
                            enqueue(nr, nc)
            else:
                for dbit, dr, dc, opp in DIRS:
                    nr, nc = r + dr, c + dc
                    if not (0 <= nr < rows and 0 <= nc < cols):
                        block[r][c] |= dbit
                if ch in CHAR_TO_MASK:
                    mask = CHAR_TO_MASK[ch]
                    for dbit, dr, dc, opp in DIRS:
                        set_edge(r, c, dbit, dr, dc, opp, bool(mask & dbit))
                enqueue(r, c)

    while queue:
        r, c = queue.popleft()
        in_queue[r][c] = False
        cm = conn[r][c]
        bm = block[r][c]
        unknown = 15 ^ (cm | bm)
        if not unknown:
            continue
        if cm.bit_count() == 2:
            for dbit, dr, dc, opp in DIRS:
                if unknown & dbit:
                    set_edge(r, c, dbit, dr, dc, opp, False)
        elif bm.bit_count() == 2:
            for dbit, dr, dc, opp in DIRS:
                if unknown & dbit:
                    set_edge(r, c, dbit, dr, dc, opp, True)

    return [
        "".join(
            "#" if is_obs[r][c] else (MASK_TO_CHAR[conn[r][c]] if conn[r][c].bit_count() == 2 else ".")
            for c in range(cols)
        )
        for r in range(rows)
    ]


def solve_single_loop(grid: List[str]) -> List[str]:
    """Repairs all damaged traces into a single closed loop (Part 2)."""
    rows = len(grid)
    cols = len(grid[0])
    total_traces = sum(ch != "#" for row in grid for ch in row)
    is_obs = [[grid[r][c] == "#" for c in range(cols)] for r in range(rows)]

    def propagate(
        conn: List[List[int]],
        block: List[List[int]],
        end: List[int],
        clen: List[int],
        closed_loops: int,
    ) -> Optional[Tuple[List[List[int]], List[List[int]], List[int], List[int], int]]:
        q: deque[Tuple[int, int]] = deque()
        inq = [[False] * cols for _ in range(rows)]
        for r in range(rows):
            for c in range(cols):
                if not is_obs[r][c]:
                    q.append((r, c))
                    inq[r][c] = True

        def enq(r: int, c: int):
            if 0 <= r < rows and 0 <= c < cols and not is_obs[r][c] and not inq[r][c]:
                inq[r][c] = True
                q.append((r, c))

        def set_block(r: int, c: int, dbit: int, dr: int, dc: int, opp: int) -> bool:
            if conn[r][c] & dbit:
                return False
            if not (block[r][c] & dbit):
                block[r][c] |= dbit
                enq(r, c)
            nr, nc = r + dr, c + dc
            if 0 <= nr < rows and 0 <= nc < cols and not is_obs[nr][nc]:
                if conn[nr][nc] & opp:
                    return False
                if not (block[nr][nc] & opp):
                    block[nr][nc] |= opp
                    enq(nr, nc)
            return True

        def set_conn(r: int, c: int, dbit: int, dr: int, dc: int, opp: int) -> bool:
            nonlocal closed_loops
            if block[r][c] & dbit:
                return False
            nr, nc = r + dr, c + dc
            if not (0 <= nr < rows and 0 <= nc < cols) or is_obs[nr][nc]:
                return False
            if block[nr][nc] & opp:
                return False
            if conn[r][c] & dbit:
                return True
            conn[r][c] |= dbit
            conn[nr][nc] |= opp
            if conn[r][c].bit_count() > 2 or conn[nr][nc].bit_count() > 2:
                return False
            enq(r, c)
            enq(nr, nc)

            u = r * cols + c
            v = nr * cols + nc
            eu, ev = end[u], end[v]
            if eu == v:
                if clen[u] != total_traces:
                    return False
                closed_loops += 1
            else:
                new_len = clen[u] + clen[v]
                end[eu] = ev
                end[ev] = eu
                clen[eu] = new_len
                clen[ev] = new_len
                if new_len < total_traces:
                    er1, ec1 = divmod(eu, cols)
                    er2, ec2 = divmod(ev, cols)
                    if abs(er1 - er2) + abs(ec1 - ec2) == 1:
                        for db, ddr, ddc, oopp in DIRS:
                            if er1 + ddr == er2 and ec1 + ddc == ec2:
                                if not ((conn[er1][ec1] | block[er1][ec1]) & db):
                                    if not set_block(er1, ec1, db, ddr, ddc, oopp):
                                        return False
                                break
            return True

        while q:
            r, c = q.popleft()
            inq[r][c] = False
            cm, bm = conn[r][c], block[r][c]
            if (cm & bm) or cm.bit_count() > 2 or bm.bit_count() > 2:
                return None
            unk = 15 ^ (cm | bm)
            if not unk:
                continue
            if cm.bit_count() == 2:
                for dbit, dr, dc, opp in DIRS:
                    if unk & dbit and not set_block(r, c, dbit, dr, dc, opp):
                        return None
            elif bm.bit_count() == 2:
                for dbit, dr, dc, opp in DIRS:
                    if unk & dbit and not set_conn(r, c, dbit, dr, dc, opp):
                        return None
            elif cm.bit_count() == 1:
                u = r * cols + c
                if clen[u] < total_traces:
                    eu = end[u]
                    er, ec = divmod(eu, cols)
                    if abs(r - er) + abs(c - ec) == 1:
                        for dbit, dr, dc, opp in DIRS:
                            if r + dr == er and c + dc == ec and (unk & dbit):
                                if not set_block(r, c, dbit, dr, dc, opp):
                                    return None
        return conn, block, end, clen, closed_loops

    conn = [[0] * cols for _ in range(rows)]
    block = [[0] * cols for _ in range(rows)]
    end = list(range(rows * cols))
    clen = [1] * (rows * cols)
    closed_loops = 0

    for r in range(rows):
        for c in range(cols):
            if is_obs[r][c]:
                for dbit, dr, dc, opp in DIRS:
                    nr, nc = r + dr, c + dc
                    if 0 <= nr < rows and 0 <= nc < cols and not is_obs[nr][nc]:
                        block[nr][nc] |= opp
            else:
                for dbit, dr, dc, opp in DIRS:
                    nr, nc = r + dr, c + dc
                    if not (0 <= nr < rows and 0 <= nc < cols):
                        block[r][c] |= dbit

    for r in range(rows):
        for c in range(cols):
            ch = grid[r][c]
            if ch in CHAR_TO_MASK:
                m = CHAR_TO_MASK[ch]
                for dbit, dr, dc, opp in DIRS:
                    nr, nc = r + dr, c + dc
                    if m & dbit:
                        if not (conn[r][c] & dbit):
                            conn[r][c] |= dbit
                            conn[nr][nc] |= opp
                            u, v = r * cols + c, nr * cols + nc
                            eu, ev = end[u], end[v]
                            if eu == v:
                                closed_loops += 1
                            else:
                                nl = clen[u] + clen[v]
                                end[eu] = ev
                                end[ev] = eu
                                clen[eu] = nl
                                clen[ev] = nl
                    else:
                        block[r][c] |= dbit
                        if 0 <= nr < rows and 0 <= nc < cols and not is_obs[nr][nc]:
                            block[nr][nc] |= opp

    state = propagate(conn, block, end, clen, closed_loops)
    assert state is not None

    def search(conn, block, end, clen, closed_loops):
        best = None
        for r in range(rows):
            for c in range(cols):
                if is_obs[r][c]:
                    continue
                unk = 15 ^ (conn[r][c] | block[r][c])
                if unk:
                    score = (0 if conn[r][c].bit_count() == 1 else 1, unk.bit_count())
                    if best is None or score < best[0]:
                        for dbit, dr, dc, opp in DIRS:
                            if unk & dbit:
                                best = (score, r, c, dbit, dr, dc, opp)
                                break
                        if score == (0, 2):
                            break
            if best and best[0] == (0, 2):
                break
        if best is None:
            return conn if closed_loops == 1 else None

        _, r, c, dbit, dr, dc, opp = best
        nr, ncc = r + dr, c + dc
        for try_conn in (True, False):
            nc = [row[:] for row in conn]
            nb = [row[:] for row in block]
            ne = end[:]
            nl = clen[:]
            ncl = closed_loops
            ok = True
            if try_conn:
                u, v = r * cols + c, nr * cols + ncc
                eu, ev = ne[u], ne[v]
                if eu == v:
                    if nl[u] != total_traces:
                        ok = False
                    else:
                        ncl += 1
                else:
                    nlen = nl[u] + nl[v]
                    ne[eu] = ev
                    ne[ev] = eu
                    nl[eu] = nlen
                    nl[ev] = nlen
                nc[r][c] |= dbit
                nc[nr][ncc] |= opp
                if nc[r][c].bit_count() > 2 or nc[nr][ncc].bit_count() > 2:
                    ok = False
            else:
                nb[r][c] |= dbit
                nb[nr][ncc] |= opp
            if ok:
                pr = propagate(nc, nb, ne, nl, ncl)
                if pr is not None:
                    sol = search(*pr)
                    if sol is not None:
                        return sol
        return None

    sol = search(*state)
    assert sol is not None, "No single-loop solution found"
    return [
        "".join("#" if is_obs[r][c] else MASK_TO_CHAR[sol[r][c]] for c in range(cols))
        for r in range(rows)
    ]


def solve_part1(grid: List[str]) -> int:
    return compute_print_time(deduce_board(grid))


def solve_part2(grid: List[str]) -> int:
    return compute_print_time(solve_single_loop(grid))


def main():
    parser = argparse.ArgumentParser(description="AoC 2026 Day 9 Solution")
    parser.add_argument("input_file", nargs="?", default="input.txt", help="Input file path")
    args = parser.parse_args()

    grid = read_input(Path(args.input_file))
    print(f"Part 1: {solve_part1(grid)}")
    print(f"Part 2: {solve_part2(grid)}")


if __name__ == "__main__":
    main()
