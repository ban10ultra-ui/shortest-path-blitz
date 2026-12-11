"""Fuzz main.solve against a Bellman-Ford reference."""
import random
import sys

sys.path.insert(0, "..")
from main import solve

INF = float("inf")


def reference(n, edges, queries):
    out = []
    cache = {}
    for s, t in queries:
        if s not in cache:
            d = [INF] * n
            d[s] = 0
            for _ in range(n - 1):
                changed = False
                for u, v, w in edges:
                    if d[u] != INF and d[u] + w < d[v]:
                        d[v] = d[u] + w
                        changed = True
                if not changed:
                    break
            cache[s] = d
        d = cache[s][t]
        out.append(-1 if d == INF else d)
    return out


def run_case(rng, n, m, q, wlo, whi, label):
    edges = []
    for _ in range(m):
        u = rng.randrange(n)
        v = rng.randrange(n)  # self-loops allowed
        w = rng.randint(wlo, whi)
        edges.append((u, v, w))
    queries = [(rng.randrange(n), rng.randrange(n)) for _ in range(q)]
    lines = [f"{n} {m} {q}"]
    lines += [f"{u} {v} {w}" for u, v, w in edges]
    lines += [f"{s} {t}" for s, t in queries]
    data = ("\n".join(lines) + "\n").encode()
    got = [int(x) for x in solve(data).split()]
    want = reference(n, edges, queries)
    if got != want:
        print("FAIL", label)
        print(data.decode())
        print("got", got)
        print("want", want)
        sys.exit(1)


rng = random.Random(20261211)
cases = 0
# general weights, small graphs (bidirectional path: few sources likely)
for i in range(300):
    n = rng.randint(1, 30)
    run_case(rng, n, rng.randint(0, 120), rng.randint(0, 40), 0, 10**12, f"general-{i}")
    cases += 1
# zero weights only
for i in range(60):
    n = rng.randint(1, 40)
    run_case(rng, n, rng.randint(0, 150), rng.randint(0, 60), 0, 0, f"zero-{i}")
    cases += 1
# 0/1 weights
for i in range(80):
    n = rng.randint(1, 40)
    run_case(rng, n, rng.randint(0, 200), rng.randint(0, 80), 0, 1, f"01-{i}")
    cases += 1
# uniform weight
for i in range(40):
    n = rng.randint(1, 40)
    c = rng.randint(1, 10**9)
    run_case(rng, n, rng.randint(0, 150), rng.randint(0, 60), c, c, f"uniform-{i}")
    cases += 1
# small integer weights (many ties / zero cycles)
for i in range(120):
    n = rng.randint(1, 50)
    run_case(rng, n, rng.randint(0, 300), rng.randint(0, 100), 0, 3, f"small-{i}")
    cases += 1
# many sources, one target each (bidirectional disabled path), sparse
for i in range(40):
    n = rng.randint(50, 120)
    run_case(rng, n, rng.randint(0, 200), rng.randint(100, 300), 0, 10**6, f"many-src-{i}")
    cases += 1
# dense
for i in range(20):
    n = rng.randint(10, 25)
    run_case(rng, n, n * n, rng.randint(0, 100), 0, 100, f"dense-{i}")
    cases += 1
# no edges / single node / no queries
for n, m, q in [(1, 0, 0), (5, 0, 3), (1, 0, 1), (3, 2, 0)]:
    run_case(rng, n, m, q, 0, 5, f"edge-{n}-{m}-{q}")
    cases += 1

print(f"ALL {cases} FUZZ CASES PASS")
