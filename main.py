"""Fastest multi-source shortest paths over up to 32 directed road maps.

Reads the single file in /input and writes one "count sum" line per map
to the matching file in /output.

Speed notes (all standard library, deterministic):
- Integers are parsed in one C-level pass.  The input layout is fixed
  (plain decimal integers separated by single spaces and LFs), so the
  bytes translate to a JSON array and the standard library's C JSON
  scanner (_json, the accelerator behind json) parses it about twice
  as fast as map(int, data.split()); that plain parser is the fallback
  if the accelerator is unavailable.
- Roads are packed ints (target << 20 | weight; weights are at most
  10**6 < 2**20) in per-node adjacency lists, built from C-level
  stride slices of the parsed numbers.
- Dijkstra runs once per map from all hubs together.  Heap entries are
  packed ints (distance << 13 | node; nodes are below 5000 < 2**13),
  pushed/popped through the C _heapq module (the accelerator behind
  heapq) so no Python heapq module is compiled on every run.
- Maps whose road lengths are all at most 16 use Dial's algorithm: a
  circular array of 17 or fewer buckets, since queued distances span
  at most the largest road length.  A sampled maximum decides whether
  computing the exact maximum is worthwhile.
- A settled flag discards stale queue entries, and the search stops
  as soon as every discovered node is settled: the remaining queue
  can only hold stale entries, and undiscovered nodes are unreachable
  (any path to one would cross a discovered unsettled node, or a
  settled node whose roads were already relaxed).  This also skips
  relaxing the last settled node's roads.
"""

from os import environ, listdir
from _heapq import heappop, heappush

INF = 1 << 62
_TABLE = bytes.maketrans(b" \n", b",,")

try:
    from _json import make_scanner as _make_scanner

    class _ScannerContext:
        object_hook = None
        object_pairs_hook = None
        parse_int = int
        parse_float = float
        parse_constant = int
        strict = True

    _scan = _make_scanner(_ScannerContext)
    if _scan("[1,2]", 0)[0] != [1, 2]:
        _scan = None
except Exception:
    _scan = None


def _parse(data):
    if _scan is not None:
        # The input ends with an LF, which becomes a comma, so a final
        # 0 closes the array; it sits past the last map and is ignored.
        return _scan((b"[" + data.translate(_TABLE) + b"0]").decode(), 0)[0]
    return list(map(int, data.split()))


def solve(data):
    nums = _parse(data)
    out = []
    append = out.append
    pop = heappop
    push = heappush
    p = 1
    for _ in range(nums[0]):
        n, m, s = nums[p], nums[p + 1], nums[p + 2]
        p += 3
        hubs = nums[p:p + s]
        p += s
        adj = [[] for _ in range(n)]
        wmax = 17  # sentinel: use the heap unless small weights are proven
        if m:
            end = p + 3 * m
            ws = nums[p + 2:end:3]
            for u, v, w in zip(nums[p:end:3], nums[p + 1:end:3], ws):
                adj[u].append((v << 20) | w)
            p = end
            if max(ws[::(m >> 9) + 1]) <= 16:
                wmax = max(ws)
        dist = [INF] * n
        seen = bytearray(n)
        discovered = s
        count = 0
        total = 0
        if wmax <= 16 and m:
            # Dial's algorithm with a circular bucket array.
            mod = wmax + 1
            buckets = [[] for _ in range(mod)]
            for h in hubs:
                dist[h] = 0
                buckets[0].append(h)
            cur = 0
            idx = 0
            while True:
                bucket = buckets[idx]
                while bucket:
                    u = bucket.pop()
                    if seen[u] or dist[u] != cur:
                        continue
                    seen[u] = 1
                    count += 1
                    total += cur
                    if count == n:
                        break
                    for packed in adj[u]:
                        v = packed >> 20
                        w = packed & 1048575
                        nd = cur + w
                        dv = dist[v]
                        if nd < dv:
                            if dv == INF:
                                discovered += 1
                            dist[v] = nd
                            j = idx + w
                            if j >= mod:
                                j -= mod
                            buckets[j].append(v)
                if count >= discovered:
                    break
                cur += 1
                idx += 1
                if idx == mod:
                    idx = 0
        else:
            for h in hubs:
                dist[h] = 0
            # Sorted hub entries (all distance 0) form a valid heap.
            heap = sorted(hubs)
            while heap:
                entry = pop(heap)
                u = entry & 8191
                if seen[u]:
                    continue
                seen[u] = 1
                count += 1
                d = entry >> 13
                total += d
                if count == n:
                    break
                for packed in adj[u]:
                    v = packed >> 20
                    nd = d + (packed & 1048575)
                    dv = dist[v]
                    if nd < dv:
                        if dv == INF:
                            discovered += 1
                        dist[v] = nd
                        push(heap, (nd << 13) | v)
                if count == discovered:
                    break
        append(f"{count} {total}")
    return ("\n".join(out) + "\n").encode()


def main():
    in_dir = environ.get("MAKEFUN_INPUT_DIR") or "/input"
    out_dir = environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    name = listdir(in_dir)[0]
    with open(in_dir + "/" + name, "rb") as f:
        data = f.read()
    out_name = name[:-3] + ".out" if name.endswith(".in") else name + ".out"
    with open(out_dir + "/" + out_name, "wb") as f:
        f.write(solve(data))


if __name__ == "__main__":
    main()
