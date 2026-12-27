# Sliding 15-Puzzle Blitz: Fastest Solver

Entry for the make.fun bounty
`u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012`.

`main.py` reads the boards in `/input/<id>.in` (four lines of four
integers per board, boards back to back) and writes one line per board
to `/output/<id>.out`: the fewest single-tile slides that solve it.

## Method

Exact A* (`f = g + h`, buckets by `f`, largest `g` first inside a
bucket, boards reopened when reached with fewer moves), so the answer
is proven optimal by the search itself.

The heuristic is the maximum of four additive pattern-database bounds:
two partitions of the 15 tiles into three groups of five —

- {1,2,3,5,6}, {4,7,8,11,12}, {9,10,13,14,15}
- {1,2,3,4,8}, {5,6,7,9,13}, {10,11,12,14,15}

— each also evaluated under the board's transpose symmetry, which
reuses the same tables. For one group, `tables.txt` holds a table
worked out beforehand by 0-1 BFS over the abstract problem where
blank moves through non-group tiles cost 0 and sliding a group tile
costs 1: for every placement of the group's five tiles it stores the
fewest group-tile moves that bring them home (minimised over the
blank's cell) minus the group's Manhattan sum. A partition's bound is
the board's Manhattan distance plus its three stored deviations; it
never overshoots, because every real move slides a tile of exactly
one group. Tables are zlib-compressed and base64-encoded, one per
line, and unpacked once per run.

Pure Python 3 standard library; no network.

[![make.fun · u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012.svg)](https://make.fun/bounty/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012)
[![rank](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/dyn92/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/rank.svg)](https://make.fun/bounty/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012)
[![reward](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/dyn92/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/reward.svg)](https://make.fun/bounty/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012)
