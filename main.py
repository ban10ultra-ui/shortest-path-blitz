"""Shortest Path Blitz solver.

Input (one case file):  n m q
  then m directed edges:  u v w   (0 <= u,v < n, 0 <= w <= 10^12)
  then q queries:         s t
Output: q lines; line i is the exact shortest distance s -> t, or -1 if
unreachable.  A query with s == t answers 0.

Strategy: group queries by source and run one search per distinct source,
stopping as soon as every target of that source is settled.  The search
variant is chosen from the weight range:
  * all weights 0            -> DFS reachability (answer 0 / -1)
  * all weights equal c > 0  -> BFS, answer = hops * c
  * weights in {0, 1}        -> 0-1 BFS (deque)
  * otherwise                -> Dijkstra with a binary heap; when there
    are few sources and a source has at most 3 targets, bidirectional
    Dijkstra per target (with an abort that falls back to plain Dijkstra
    if the backward side explodes on an unreachable target).
Distances live in one reused list; only touched entries are reset, so a
search costs O(reach), never O(n) per source.  Edges are stored packed
into single ints, (w << shift) | v, which keeps the hot loop free of
tuple unpacking.
"""

import sys
from collections import deque
from heapq import heappop, heappush

INF = 10 ** 30


def solve(data):
    nums = list(map(int, data.split()))
    if not nums:
        return ""
    n = nums[0]
    m = nums[1]
    q = nums[2]

    answers = [-1] * q
    if q == 0:
        return ""
    end = 3 + 3 * m
    # Group queries by source: source -> {target: [query indices]}.
    by_source = {}
    qi = 0
    for s, t in zip(nums[end::2], nums[end + 1::2]):
        if s == t:
            answers[qi] = 0
        else:
            tmap = by_source.get(s)
            if tmap is None:
                by_source[s] = {t: [qi]}
            else:
                lst = tmap.get(t)
                if lst is None:
                    tmap[t] = [qi]
                else:
                    lst.append(qi)
        qi += 1

    if m == 0 or not by_source:
        return "\n".join(map(str, answers)) + "\n"

    shift = max(1, (n - 1).bit_length())
    mask = (1 << shift) - 1
    ws = nums[5:end:3]
    wmin = min(ws)
    wmax = max(ws)
    adj = [[] for _ in range(n)]
    for u, v, w in zip(nums[3:end:3], nums[4:end:3], ws):
        adj[u].append((w << shift) | v)
    del nums, ws

    dist = [INF] * n
    touched = []
    tapp = touched.append

    if wmax == 0:
        # Reachability only: every reachable target is at distance 0.
        seen = bytearray(n)
        for s, tmap in by_source.items():
            if not adj[s]:
                continue
            need = set(tmap)
            stack = [s]
            seen[s] = 1
            tapp(s)
            while stack:
                u = stack.pop()
                for e in adj[u]:
                    v = e & mask
                    if not seen[v]:
                        seen[v] = 1
                        tapp(v)
                        stack.append(v)
                        if v in need:
                            need.discard(v)
                            for qi in tmap[v]:
                                answers[qi] = 0
                            if not need:
                                stack.clear()
                                break
            for v in touched:
                seen[v] = 0
            del touched[:]
    elif wmin == wmax:
        # Uniform weight c > 0: BFS hop counts scaled by c.
        c = wmax
        for s, tmap in by_source.items():
            if not adj[s]:
                continue
            need = set(tmap)
            dist[s] = 0
            tapp(s)
            dq = deque([s])
            popleft = dq.popleft
            append = dq.append
            while dq:
                u = popleft()
                du = dist[u] + 1
                for e in adj[u]:
                    v = e & mask
                    if dist[v] == INF:
                        dist[v] = du
                        tapp(v)
                        append(v)
                        if v in need:
                            need.discard(v)
                            d = du * c
                            for qi in tmap[v]:
                                answers[qi] = d
                            if not need:
                                dq.clear()
                                break
            for v in touched:
                dist[v] = INF
            del touched[:]
    elif wmax == 1:
        # 0-1 BFS.
        for s, tmap in by_source.items():
            if not adj[s]:
                continue
            need = set(tmap)
            dist[s] = 0
            tapp(s)
            dq = deque([s])
            popleft = dq.popleft
            append = dq.append
            appendleft = dq.appendleft
            while dq:
                u = popleft()
                du = dist[u]
                if u in need:
                    need.discard(u)
                    for qi in tmap[u]:
                        answers[qi] = du
                    if not need:
                        break
                for e in adj[u]:
                    v = e & mask
                    w = e >> shift
                    nd = du + w
                    if nd < dist[v]:
                        if dist[v] == INF:
                            tapp(v)
                        dist[v] = nd
                        if w:
                            append(v)
                        else:
                            appendleft(v)
            for v in touched:
                dist[v] = INF
            del touched[:]
    else:
        # General Dijkstra.  Reverse adjacency is built lazily, only if a
        # bidirectional run is worthwhile.
        radj = None
        few_sources = len(by_source) <= 32
        distb = [INF] * n
        touchedb = []
        push = heappush
        pop = heappop
        for s, tmap in by_source.items():
            if not adj[s]:
                continue
            need = None
            if few_sources and len(tmap) <= 3:
                if radj is None:
                    radj = [[] for _ in range(n)]
                    for u in range(n):
                        for e in adj[u]:
                            radj[e & mask].append((e & ~mask) | u)
                need = set(tmap)
                for t in list(need):
                    d = bidirectional(s, t, adj, radj, dist, distb,
                                      touched, touchedb, shift, mask)
                    if d is None:
                        break  # aborted: plain Dijkstra takes the rest
                    need.discard(t)
                    if d != INF:
                        for qi in tmap[t]:
                            answers[qi] = d
                if not need:
                    continue
            if need is None:
                need = set(tmap)
            dist[s] = 0
            tapp(s)
            heap = [(0, s)]
            while heap:
                d, u = pop(heap)
                if d != dist[u]:
                    continue
                if u in need:
                    need.discard(u)
                    for qi in tmap[u]:
                        answers[qi] = d
                    if not need:
                        break
                for e in adj[u]:
                    v = e & mask
                    nd = d + (e >> shift)
                    dv = dist[v]
                    if nd < dv:
                        if dv == INF:
                            tapp(v)
                        dist[v] = nd
                        push(heap, (nd, v))
            for v in touched:
                dist[v] = INF
            del touched[:]

    return "\n".join(map(str, answers)) + "\n"


def bidirectional(s, t, adj, radj, distf, distb, tf, tb, shift, mask):
    """Exact bidirectional Dijkstra; returns the distance, INF if
    unreachable, or None if aborted.  Aborts when the backward side
    explodes while the forward side stays tiny (the signature of an
    unreachable target in a big component): plain Dijkstra, whose work
    the reach bound caps, is then cheaper.  Resets the dist arrays it
    touched before returning."""
    push = heappush
    pop = heappop
    tfapp = tf.append
    tbapp = tb.append
    distf[s] = 0
    tfapp(s)
    distb[t] = 0
    tbapp(t)
    hf = [(0, s)]
    hb = [(0, t)]
    best = INF
    popf = 0
    popb = 0
    aborted = False
    while hf and hb:
        # Clean stale tops, then apply the termination rule.
        while hf and hf[0][0] != distf[hf[0][1]]:
            pop(hf)
        while hb and hb[0][0] != distb[hb[0][1]]:
            pop(hb)
        if not hf or not hb:
            break
        if hf[0][0] + hb[0][0] >= best:
            break
        if popb > 1200 and popb > 6 * popf + 600:
            aborted = True
            break
        if hf[0][0] <= hb[0][0]:
            popf += 1
            d, u = pop(hf)
            du_b = distb[u]
            if du_b != INF and d + du_b < best:
                best = d + du_b
            for e in adj[u]:
                v = e & mask
                nd = d + (e >> shift)
                if nd < distf[v]:
                    if distf[v] == INF:
                        tfapp(v)
                    distf[v] = nd
                    push(hf, (nd, v))
                dv_b = distb[v]
                if dv_b != INF and nd + dv_b < best:
                    best = nd + dv_b
        else:
            popb += 1
            d, u = pop(hb)
            du_f = distf[u]
            if du_f != INF and d + du_f < best:
                best = d + du_f
            for e in radj[u]:
                v = e & mask
                nd = d + (e >> shift)
                if nd < distb[v]:
                    if distb[v] == INF:
                        tbapp(v)
                    distb[v] = nd
                    push(hb, (nd, v))
                dv_f = distf[v]
                if dv_f != INF and nd + dv_f < best:
                    best = nd + dv_f
    for v in tf:
        distf[v] = INF
    del tf[:]
    for v in tb:
        distb[v] = INF
    del tb[:]
    return None if aborted else best


def main():
    import os

    argv = sys.argv
    if len(argv) >= 3:
        with open(argv[1], "rb") as f:
            data = f.read()
        out = solve(data)
        with open(argv[2], "w") as f:
            f.write(out)
        return
    if os.path.isdir("/input"):
        names = [x for x in os.listdir("/input") if x.endswith(".in")]
        if names:
            name = names[0]
            with open(os.path.join("/input", name), "rb") as f:
                data = f.read()
            out = solve(data)
            os.makedirs("/output", exist_ok=True)
            with open(os.path.join("/output", name[:-3] + ".out"), "w") as f:
                f.write(out)
            return
    data = sys.stdin.buffer.read()
    sys.stdout.write(solve(data))


if __name__ == "__main__":
    main()
