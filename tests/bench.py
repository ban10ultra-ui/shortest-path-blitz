"""Generate bound-size cases and time main.py end-to-end (startup included)."""
import random
import subprocess
import sys
import time

rng = random.Random(99)


def emit(name, n, edges, queries):
    with open(f"/tmp/bench-{name}.in", "w") as f:
        f.write(f"{n} {len(edges)} {len(queries)}\n")
        for u, v, w in edges:
            f.write(f"{u} {v} {w}\n")
        for s, t in queries:
            f.write(f"{s} {t}\n")


def rand_edges(n, m, wmax=10**12):
    return [(rng.randrange(n), rng.randrange(n), rng.randint(0, wmax)) for _ in range(m)]


# 1. few sources, big graph (p1-like)
n, m = 25000, 60000
edges = rand_edges(n, m)
srcs = [rng.randrange(n) for _ in range(4)]
emit("few-src", n, edges, [(rng.choice(srcs), rng.randrange(n)) for _ in range(50000)])

# 2. single source, 50k queries
emit("one-src", n, edges, [(srcs[0], rng.randrange(n)) for _ in range(50000)])

# 3. many small components: 5000 comps of 5 nodes, queries inside/across
edges = []
for c in range(5000):
    b = c * 5
    for _ in range(12):
        edges.append((b + rng.randrange(5), b + rng.randrange(5), rng.randint(0, 100)))
emit("components", 25000, edges, [(rng.randrange(25000), rng.randrange(25000)) for _ in range(50000)])

# 4. grid 158x158 single-pair queries (bidirectional territory)
g = 158
n = g * g
edges = []
for r in range(g):
    for c in range(g):
        u = r * g + c
        if c + 1 < g:
            edges.append((u, u + 1, rng.randint(1, 9)))
            edges.append((u + 1, u, rng.randint(1, 9)))
        if r + 1 < g:
            edges.append((u, u + g, rng.randint(1, 9)))
            edges.append((u + g, u, rng.randint(1, 9)))
emit("grid-pairs", n, edges, [(rng.randrange(n), rng.randrange(n)) for _ in range(30)])

# 5. no edges, 50k queries
emit("no-edges", 25000, [], [(rng.randrange(25000), rng.randrange(25000)) for _ in range(50000)])

# 6. 0/1 weights, few sources
edges = [(rng.randrange(25000), rng.randrange(25000), rng.randint(0, 1)) for _ in range(60000)]
emit("01-weights", 25000, edges, [(rng.choice(srcs), rng.randrange(25000)) for _ in range(50000)])

# 7. chain 25k, sources near start (reach ~ 25k each, 6 sources)
edges = [(i, i + 1, rng.randint(0, 10**12)) for i in range(24999)]
emit("chain", 25000, edges, [(rng.choice([0, 10, 20, 30, 40, 50]), rng.randrange(25000)) for _ in range(50000)])

# 8. dense-ish single source: 25k nodes, 60k edges all reachable
edges = [(i, i + 1, rng.randint(1, 100)) for i in range(24999)]
edges += rand_edges(25000, 35000, 10**6)
emit("dense-src", 25000, edges, [(0, rng.randrange(25000)) for _ in range(50000)])

names = ["few-src", "one-src", "components", "grid-pairs", "no-edges", "01-weights", "chain", "dense-src"]
for name in names:
    times = []
    for _ in range(5):
        t0 = time.perf_counter()
        subprocess.run([sys.executable, "../main.py", f"/tmp/bench-{name}.in", f"/tmp/bench-{name}.out"], check=True)
        times.append(time.perf_counter() - t0)
    print(f"{name:12s} min={min(times)*1000:7.1f}ms  median={sorted(times)[2]*1000:7.1f}ms")
