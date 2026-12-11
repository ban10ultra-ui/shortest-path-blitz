# Shortest Path Blitz: Fastest Solver Wins

![bounty](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6.svg)
![rank](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/ban10ultra-ui/shortest-path-blitz/rank.svg)
![reward](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/ban10ultra-ui/shortest-path-blitz/reward.svg)

Exact shortest-path solver for the make.fun bounty "Shortest Path Blitz:
Fastest Solver Wins". Python 3.13, standard library only.

## I/O contract

The program reads the single case file `/input/<id>.in` and writes
`/output/<id>.out`. Input format:

```
n m q
u v w      (m directed edges, 0 <= u,v < n, 0 <= w <= 10^12)
s t        (q queries)
```

Output: one line per query — the exact shortest distance from `s` to
`t`, or `-1` if `t` is unreachable from `s`. A query with `s == t`
answers `0`. Distances are exact integers (paths can exceed 2^53).

## Algorithm

Queries are grouped by source; one search per distinct source answers
all of its queries, stopping as soon as every target is settled. The
search variant is selected from the weight range found while parsing:

| weights | search |
| --- | --- |
| all `0` | DFS reachability |
| all equal `c > 0` | BFS, answer = hops × c |
| subset of `{0, 1}` | 0-1 BFS (deque) |
| general | Dijkstra with a binary heap |
| general, ≤ 32 sources, ≤ 3 targets/source | bidirectional Dijkstra per target, aborting to plain Dijkstra if the backward side explodes (unreachable target in a large component) |

Speed details:

- Fast parse: `list(map(int, data.split()))`, then C-speed slicing for
  edge/query columns and `min`/`max` weight scan.
- Edges packed into single ints `(w << shift) | v`, so the Dijkstra
  hot loop does one shift/mask instead of tuple unpacking (measured
  faster than tuple adjacency, CSR tuples, CSR parallel arrays, and
  int-packed heap entries).
- One reused distance array; only touched entries are reset, so each
  search costs O(reach), never O(n) per source.
- Early exit the moment the last needed target is popped.
- `s == t` queries and sources with no out-edges are answered without
  any search; the no-edges case short-circuits entirely.

## Tests

- All kit examples (`ex1-brief`, `ex2-edges`, `ex3-single`,
  `p1-practice`) match byte-for-byte.
- `tests/fuzz.py`: 664 randomized cases checked against a Bellman-Ford
  reference — general/zero/0-1/uniform/small-integer weights, dense
  and sparse graphs, self-loops, multi-edges, disconnected graphs,
  many-source and single-pair shapes.
- `tests/bench.py`: bound-size cases (25k nodes, 60k edges, 50k
  queries) across few-source, single-source, component, grid,
  no-edge, 0/1-weight, chain, and dense profiles.
- Two runs on the same input produce byte-identical output.

## License

MIT — see `LICENSE`.
