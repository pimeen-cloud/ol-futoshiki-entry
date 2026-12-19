#!/usr/bin/env python3
"""Futoshiki Blitz solver.

Reads a batch of Futoshiki puzzles and writes the solved grids.

Grading layout: the batch is the single ``.in`` file in ``/input`` and the
answer goes to ``/output/<same-stem>.out``.  When no such file exists the
program falls back to standard input / standard output, which makes the
public sample runnable by hand.

Algorithm
---------
Every cell carries a bitmask domain: bit ``v - 1`` is set while value ``v``
is still possible for that cell.  A work queue holds the cells whose domain
just shrank, and processing a cell applies three deductions:

* a decided (singleton) cell removes its value from every row/column peer;
* an inequality ``a < b`` trims ``b`` to values above the smallest value
  left in ``a`` and trims ``a`` to values below the largest value left in
  ``b`` -- because support for a ``<`` clue depends only on the other
  side's extreme value, this bound trim is full arc consistency for the
  clue, and queueing the trimmed cell carries the bound along chains of
  inequalities through still-empty cells;
* once the queue drains, each row and column is scanned for hidden
  singles (a value that fits in only one cell of the unit) with two
  running bitmasks, ``seen_once`` / ``seen_twice``; any assignment found
  re-enters the queue.

Search branches on the undecided cell with the fewest remaining values
(minimum-remaining-values), breaking ties toward the cell carrying the
most inequality clues, copies the 64-or-fewer domain masks, assigns one
value, and propagates again.  Puzzles are guaranteed a unique solution,
so the first complete grid found is the answer.

Only the standard library is used; in fact only ``os`` and ``sys``.
"""

import os
import sys

# Per-size static structure, built once and shared by every puzzle of that
# size in the batch: (peers, units) where peers[i] is the tuple of cells
# sharing a row or column with cell i and units is every row and column.
_STRUCTURE = {}


def structure(n):
    cached = _STRUCTURE.get(n)
    if cached is not None:
        return cached
    peers = []
    for r in range(n):
        for c in range(n):
            cell_peers = [r * n + cc for cc in range(n) if cc != c]
            cell_peers += [rr * n + c for rr in range(n) if rr != r]
            peers.append(tuple(cell_peers))
    units = [tuple(r * n + c for c in range(n)) for r in range(n)]
    units += [tuple(r * n + c for r in range(n)) for c in range(n)]
    cached = (tuple(peers), tuple(units))
    _STRUCTURE[n] = cached
    return cached


def solve(n, givens, inequalities):
    """Solve one puzzle.

    ``givens`` is a flat list of n*n ints (0 = empty), ``inequalities`` a
    flat list of cell-index pairs (smaller, larger).  Returns the flat
    list of solved values, or None if the puzzle has no solution.
    """
    m = n * n
    full = (1 << n) - 1
    peers, units = structure(n)

    # smaller_than[i]: cells that must exceed cell i.
    # larger_than[i]: cells that must stay below cell i.
    smaller_than = [[] for _ in range(m)]
    larger_than = [[] for _ in range(m)]
    for a, b in inequalities:
        smaller_than[a].append(b)
        larger_than[b].append(a)
    # Static tie-break weight: how many clues touch each cell.
    clue_weight = [len(smaller_than[i]) + len(larger_than[i])
                   for i in range(m)]

    def propagate(dom, stack):
        """Apply all deductions to ``dom`` in place; False on conflict."""
        in_queue = bytearray(m)
        for i in stack:
            in_queue[i] = 1
        while True:
            while stack:
                i = stack.pop()
                in_queue[i] = 0
                di = dom[i]
                if di == 0:
                    return False
                if di & (di - 1) == 0:
                    # Decided cell: its value leaves the row and column.
                    for p in peers[i]:
                        dp = dom[p]
                        if dp & di:
                            dp &= ~di
                            if dp == 0:
                                return False
                            dom[p] = dp
                            if not in_queue[p]:
                                in_queue[p] = 1
                                stack.append(p)
                below = smaller_than[i]
                if below:
                    # i < j, so j keeps only values above min(dom[i]).
                    keep = ~((1 << (di & -di).bit_length()) - 1)
                    for j in below:
                        dj = dom[j]
                        ndj = dj & keep
                        if ndj != dj:
                            if ndj == 0:
                                return False
                            dom[j] = ndj
                            if not in_queue[j]:
                                in_queue[j] = 1
                                stack.append(j)
                above = larger_than[i]
                if above:
                    # j < i, so j keeps only values below max(dom[i]).
                    keep = (1 << (di.bit_length() - 1)) - 1
                    for j in above:
                        dj = dom[j]
                        ndj = dj & keep
                        if ndj != dj:
                            if ndj == 0:
                                return False
                            dom[j] = ndj
                            if not in_queue[j]:
                                in_queue[j] = 1
                                stack.append(j)
            # Queue drained: look for hidden singles in every unit.
            assigned = False
            for unit in units:
                seen_once = 0
                seen_twice = 0
                decided = 0
                for i in unit:
                    di = dom[i]
                    seen_twice |= seen_once & di
                    seen_once |= di
                    if di & (di - 1) == 0:
                        decided |= di
                if seen_once != full:
                    return False  # some value fits nowhere in this unit
                hidden = seen_once & ~seen_twice & ~decided
                while hidden:
                    bit = hidden & -hidden
                    hidden ^= bit
                    for i in unit:
                        if dom[i] & bit:
                            dom[i] = bit
                            if not in_queue[i]:
                                in_queue[i] = 1
                                stack.append(i)
                            assigned = True
                            break
                    else:
                        return False
            if not assigned:
                return True

    def search(dom):
        """Branch on the most constrained undecided cell."""
        best = -1
        best_size = n + 1
        best_weight = -1
        weight = clue_weight
        for i, mask in enumerate(dom):
            size = mask.bit_count()
            if 1 < size < best_size or (
                    size == best_size and size > 1
                    and weight[i] > best_weight):
                best = i
                best_size = size
                best_weight = weight[i]
        if best < 0:
            return dom
        remaining = dom[best]
        while remaining:
            bit = remaining & -remaining
            remaining ^= bit
            branch = dom[:]
            branch[best] = bit
            if propagate(branch, [best]):
                solved = search(branch)
                if solved is not None:
                    return solved
        return None

    dom = [full] * m
    seed = []
    for i, value in enumerate(givens):
        if value:
            dom[i] = 1 << (value - 1)
            seed.append(i)
    # Seed the queue with every clue endpoint as well, so the first
    # inequality trims (a < b removes N from a and 1 from b) happen even
    # when neither side is given.
    seeded = bytearray(m)
    for i in seed:
        seeded[i] = 1
    for a, b in inequalities:
        if not seeded[a]:
            seeded[a] = 1
            seed.append(a)
        if not seeded[b]:
            seeded[b] = 1
            seed.append(b)
    if not propagate(dom, seed):
        return None
    solved = search(dom)
    if solved is None:
        return None
    return [mask.bit_length() for mask in solved]


def run(data):
    """Parse a whole batch and return the answer text."""
    numbers = list(map(int, data.split()))
    pos = 0
    total = numbers[pos]
    pos += 1
    out_lines = []
    for _ in range(total):
        n = numbers[pos]
        k = numbers[pos + 1]
        pos += 2
        cells = n * n
        givens = numbers[pos:pos + cells]
        pos += cells
        inequalities = []
        for _ in range(k):
            r1, c1, r2, c2 = numbers[pos:pos + 4]
            pos += 4
            inequalities.append((r1 * n + c1, r2 * n + c2))
        grid = solve(n, givens, inequalities)
        for r in range(n):
            out_lines.append(" ".join(
                map(str, grid[r * n:(r + 1) * n])))
    return "\n".join(out_lines) + "\n"


def main():
    input_name = None
    try:
        for name in sorted(os.listdir("/input")):
            if name.endswith(".in"):
                input_name = name
                break
    except OSError:
        input_name = None
    if input_name is not None:
        with open(os.path.join("/input", input_name), "rb") as handle:
            data = handle.read()
        answer = run(data)
        os.makedirs("/output", exist_ok=True)
        output_name = input_name[:-3] + ".out"
        with open(os.path.join("/output", output_name), "w") as handle:
            handle.write(answer)
    else:
        data = sys.stdin.buffer.read()
        if data.strip():
            sys.stdout.write(run(data))


if __name__ == "__main__":
    main()
