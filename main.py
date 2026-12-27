"""Optimal 15-puzzle solver: A* guided by additive pattern databases.

Heuristic: two partitions of the 15 tiles into three groups of five, each
partition also evaluated under the board's transpose symmetry (the only
dihedral symmetry fixing the blank's goal corner), giving four lower
bounds; the search uses their maximum.

For one group, tables.txt holds a precomputed pattern database: for every
placement of the group's five tiles (packed as five nibbles, 16**5
entries), the fewest moves of those tiles needed to bring them home,
minimised over the blank's cell, minus the group's Manhattan sum (the
"deviation", always even).  In the abstract problem blank moves through
non-group tiles cost 0 and sliding a group tile costs 1, so the three
group values of a partition add up to an admissible bound: every real
move slides a tile of exactly one group.  A view's bound is therefore
the board's Manhattan distance plus the sum of its three deviations.

Search is exact A* over f = g + h with buckets by f and, inside a
bucket, largest g first.  A board is reopened whenever it is reached
with fewer moves, so the first time the goal is taken from the buckets
its g is the optimum: every shorter answer would have a smaller f and
would have been taken first.  Nothing is printed that the search has
not proven.
"""

import os
import zlib
from binascii import a2b_base64

GOAL = sum(t << (4 * (t - 1)) for t in range(1, 16))
# Transpose of a cell (row, col) -> (col, row).
TC = [(c % 4) * 4 + c // 4 for c in range(16)]
# Tile whose goal cell is the transpose of tile t's goal cell.
MT = [0] * 16
for _t in range(1, 16):
    _r, _c = divmod(_t - 1, 4)
    _cell = _c * 4 + _r
    MT[_t] = _cell + 1 if _cell < 15 else 0

# Two partitions of the tiles; tables.txt holds their six group tables
# in this order, each zlib-compressed and base64-encoded on one line.
PARTITIONS = (
    ((1, 2, 3, 5, 6), (4, 7, 8, 11, 12), (9, 10, 13, 14, 15)),
    ((1, 2, 3, 4, 8), (5, 6, 7, 9, 13), (10, 11, 12, 14, 15)),
)


def _load_tables():
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tables.txt")
    with open(path, "rb") as fh:
        lines = fh.read().split()
    return [zlib.decompress(a2b_base64(line)) for line in lines]


TABLES = _load_tables()

# Views: partition 0, its transpose, partition 1, its transpose.
# VIEW_SHIFT[view][tile] is the bit shift of the tile's cell nibble in
# the view's packed placement (three groups of five nibbles, 60 bits).
# For a transpose view the nibble holds the transposed cell of the tile,
# in the slot of the tile it is the transpose of, so the same group
# tables apply by the grid's transpose symmetry.
VIEW_SHIFT = []
VIEW_TABLES = []
for _pi, _partition in enumerate(PARTITIONS):
    for _transp in (False, True):
        _shift = [0] * 16
        for _gi, _group in enumerate(_partition):
            for _slot, _t in enumerate(_group):
                _x = MT[_t] if _transp else _t
                _shift[_x] = 20 * _gi + 4 * _slot
        VIEW_SHIFT.append(_shift)
        VIEW_TABLES.append(TABLES[3 * _pi:3 * _pi + 3])

# INFO_DIR[tile][direction]: per view (packed delta, group shift,
# group-index delta, table), flattened over the four views.  Direction
# is blank - neighbour in {1, -1, 4, -4}; the transposed-cell delta for
# those directions is {4, -4, 1, -1} respectively.
INFO_DIR = [None] * 16
for _t in range(16):
    _per = []
    for _d, _dt in ((1, 4), (-1, -4), (4, 1), (-4, -1)):
        _out = []
        for _vi in range(4):
            _s = VIEW_SHIFT[_vi][_t]
            _gs = _s - _s % 20
            _dd = _dt if _vi % 2 else _d
            _out += [_dd << _s, _gs, _dd << (_s - _gs),
                     VIEW_TABLES[_vi][_gs // 20]]
        _per.append(tuple(_out))
    INFO_DIR[_t] = tuple(_per)

# NEIGH[blank]: (neighbour cell, direction index, 4*neighbour,
# (neighbour << 4) | blank) for each cell beside the blank.
NEIGH = []
for _blank in range(16):
    _r, _col = divmod(_blank, 4)
    _lst = []
    for _nb in ((_blank - 4,) if _r > 0 else ()) + \
               ((_blank + 4,) if _r < 3 else ()) + \
               ((_blank - 1,) if _col > 0 else ()) + \
               ((_blank + 1,) if _col < 3 else ()):
        _di = {1: 0, -1: 1, 4: 2, -4: 3}[_blank - _nb]
        _lst.append((_nb, _di, 4 * _nb, (_nb << 4) | _blank))
    NEIGH.append(tuple(_lst))

# MD_DELTA[(tile << 8) | (from_cell << 4) | to_cell]: change in the
# tile's Manhattan distance when it slides from_cell -> to_cell.
MD_DELTA = [0] * 4096
for _t in range(1, 16):
    _gr, _gc = divmod(_t - 1, 4)
    for _a in range(16):
        _da = abs(_a // 4 - _gr) + abs(_a % 4 - _gc)
        for _b in range(16):
            _db = abs(_b // 4 - _gr) + abs(_b % 4 - _gc)
            MD_DELTA[(_t << 8) | (_a << 4) | _b] = _db - _da


def solve(tiles):
    """Fewest single-tile slides solving one board (list of 16 ints)."""
    pos = [0] * 16
    board = 0
    md = 0
    for cell, t in enumerate(tiles):
        pos[t] = cell
        board |= t << (4 * cell)
        if t:
            md += abs(cell // 4 - (t - 1) // 4) + abs(cell % 4 - (t - 1) % 4)
    if board == GOAL:
        return 0
    blank = pos[0]

    packed = []
    dev = []
    for vi in range(4):
        shift = VIEW_SHIFT[vi]
        cmap = TC if vi % 2 else range(16)
        p = 0
        for x in range(1, 16):
            p |= cmap[pos[x]] << shift[x]
        packed.append(p)
        tab0, tab1, tab2 = VIEW_TABLES[vi]
        dev.append(tab0[p & 0xFFFFF] + tab1[(p >> 20) & 0xFFFFF] +
                   tab2[(p >> 40) & 0xFFFFF])
    p0, p1, p2, p3 = packed
    d0, d1, d2, d3 = dev
    h = md + max(dev)

    buckets = [None] * 192          # f -> list of stacks indexed by g
    curg = [-1] * 192               # largest g with a stack in buckets[f]
    sub = [None] * 128
    sub[0] = [(board, blank, -1, 0, md, p0, d0, p1, d1, p2, d2, p3, d3)]
    buckets[h] = sub
    curg[h] = 0
    seen = {board: 0}               # board -> fewest moves reaching it
    seen_get = seen.get
    info_dir = INFO_DIR
    neigh = NEIGH
    md_delta = MD_DELTA
    f = h
    while True:
        sub = buckets[f]
        if sub is None:
            f += 1
            continue
        gsel = curg[f]
        while gsel >= 0 and not sub[gsel]:
            gsel -= 1
        curg[f] = gsel
        if gsel < 0:
            f += 1
            continue
        node = sub[gsel].pop()
        (bint, blank, prev, g, md,
         p0, d0, p1, d1, p2, d2, p3, d3) = node
        if seen_get(bint) != g:
            continue
        if bint == GOAL:
            return g
        ng = g + 1
        sh_blank = 4 * blank
        for nb, di, sh_nb, md_base in neigh[blank]:
            if nb == prev:
                continue
            t = (bint >> sh_nb) & 15
            nbint = bint ^ (t << sh_blank) ^ (t << sh_nb)
            old = seen_get(nbint)
            if old is not None and old <= ng:
                continue
            (dp0, gs0, do0, tab0, dp1, gs1, do1, tab1,
             dp2, gs2, do2, tab2, dp3, gs3, do3, tab3) = info_dir[t][di]
            np0 = p0 + dp0
            idx0 = (p0 >> gs0) & 0xFFFFF
            nd0 = d0 + tab0[idx0 + do0] - tab0[idx0]
            np1 = p1 + dp1
            idx1 = (p1 >> gs1) & 0xFFFFF
            nd1 = d1 + tab1[idx1 + do1] - tab1[idx1]
            np2 = p2 + dp2
            idx2 = (p2 >> gs2) & 0xFFFFF
            nd2 = d2 + tab2[idx2 + do2] - tab2[idx2]
            np3 = p3 + dp3
            idx3 = (p3 >> gs3) & 0xFFFFF
            nd3 = d3 + tab3[idx3 + do3] - tab3[idx3]
            nd = nd0
            if nd1 > nd:
                nd = nd1
            if nd2 > nd:
                nd = nd2
            if nd3 > nd:
                nd = nd3
            nmd = md + md_delta[(t << 8) | md_base]
            seen[nbint] = ng
            nf = ng + nmd + nd
            sub2 = buckets[nf]
            if sub2 is None:
                sub2 = [None] * 128
                buckets[nf] = sub2
            stack = sub2[ng]
            child = (nbint, nb, blank, ng, nmd,
                     np0, nd0, np1, nd1, np2, nd2, np3, nd3)
            if stack is None:
                sub2[ng] = [child]
            else:
                stack.append(child)
            if ng > curg[nf]:
                curg[nf] = ng
            if nf < f:
                f = nf


def main():
    input_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    names = [n for n in os.listdir(input_dir) if n.endswith(".in")]
    name = sorted(names)[0]
    with open(os.path.join(input_dir, name), "rb") as fh:
        nums = list(map(int, fh.read().split()))
    answers = [str(solve(nums[i:i + 16])) for i in range(0, len(nums), 16)]
    os.makedirs(output_dir, exist_ok=True)
    out_name = name[:-3] + ".out"
    with open(os.path.join(output_dir, out_name), "w") as fh:
        fh.write("\n".join(answers) + "\n")


if __name__ == "__main__":
    main()
