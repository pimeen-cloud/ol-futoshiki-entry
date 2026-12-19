[![make.fun · u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
[![rank](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/pimeen-cloud/ol-futoshiki-entry/rank.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
[![reward](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/pimeen-cloud/ol-futoshiki-entry/reward.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)

# Futoshiki Blitz — Inequality Grid Solver

Entry for the make.fun bounty
[Futoshiki Blitz: Fastest Inequality Grid Solver](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989).

`main.py` (Python 3, standard library only) reads a batch of Futoshiki
puzzles — the single `.in` file in `/input` when grading, or standard
input when run by hand — and writes each solved grid, `N` lines of
space-separated numbers per puzzle, to `/output/<id>.out` (or standard
output in the by-hand mode).

## Algorithm

Each cell carries a bitmask domain: bit `v - 1` stays set while value
`v` is still possible there. A work queue holds the cells whose domain
just shrank, and processing one applies three deductions:

- a decided (singleton) cell removes its value from all row/column
  peers;
- an inequality `a < b` trims `b` to values above the smallest value
  left in `a`, and `a` to values below the largest value left in `b`.
  Support for a `<` clue depends only on the other side's extreme
  value, so this bound trim is full arc consistency for the clue, and
  queueing the trimmed cell carries bounds along chains of
  inequalities through still-empty cells;
- when the queue drains, every row and column is scanned for hidden
  singles (a value that fits in only one cell of the unit) using two
  running bitmasks, `seen_once` / `seen_twice`; any assignment found
  re-enters the queue.

Search branches on the undecided cell with the fewest remaining values
(minimum-remaining-values), ties broken toward the cell carrying the
most inequality clues, copying the domain masks and propagating again.
Puzzles have a unique solution, so the first complete grid is the
answer. Input is parsed in one `map(int, data.split())` pass and the
answer is joined once at the end.

Two variants were measured and rejected during development: dropping
the hidden-single scan made the benchmark set about 7× slower, and
ordering branch values by each cell's inequality balance was slightly
slower than plain ascending order.

## Verification

- All three public examples (`ex1-brief`, `ex2-edges`, `p1-practice`)
  reproduce the reference output byte for byte, in both stdin mode and
  `/input` → `/output` file mode.
- 300 random puzzles of sizes 4×4 and 5×5 (random Latin squares with
  cells blanked and adjacent inequalities read off, at several given /
  clue densities) were checked against an independent brute-force
  backtracking enumerator: whenever the enumerator found exactly one
  solution (116 cases) the solver returned that same grid, and in
  every case its grid was a valid completion. 50 cases with a flipped
  inequality (sometimes unsatisfiable) also agreed.
- 300 further random puzzles covering every size 4×4–8×8 all produced
  valid completions respecting givens, rows, columns, and inequalities.

## Benchmarks

Measured locally (Python 3.12, shared CPU; the grader runs 3.13) as
whole-process wall time including interpreter start, against the
1.9 s per-test cap:

| Batch | Median |
| --- | --- |
| Public practice file, 31 mixed puzzles | ~45 ms |
| 20 minimal-clue 8×8 puzzles (avg 14.1 givens, 16.3 inequalities) | ~54 ms |
| 20 minimal-clue 8×8 puzzles, inequality-heavy (avg 9.3 givens, 23.2 inequalities) | ~96 ms |
| 32 hard 8×8 puzzles, few givens / many inequalities (in-process) | ~22 ms |

"Minimal-clue" batches were generated the way the bounty describes:
random Latin squares, inequalities read off neighbouring cells, givens
added until the solution is unique, then every clue whose removal
keeps uniqueness removed.

## License

MIT — see [LICENSE](LICENSE).
