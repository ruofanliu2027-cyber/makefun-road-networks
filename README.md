[![make.fun](https://make.fun/badge/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5.svg)](https://make.fun/c/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5)
[![rank](https://make.fun/badge/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5/ruofanliu2027-cyber/makefun-road-networks/rank.svg)](https://make.fun/c/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5)
[![reward](https://make.fun/badge/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5/ruofanliu2027-cyber/makefun-road-networks/reward.svg)](https://make.fun/c/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5)

# 32 Road Networks: Fastest Python Shortest Paths

Entry for the make.fun competition above. `main.py` (Python 3.13,
standard library only) reads the single test file in `/input` — up to
32 directed weighted maps, each with 1–10 dispatch hubs — and writes
one line per map to `/output`: the number of reachable nodes and the
sum of their shortest distances from the nearest hub.

## Approach

- **Parsing:** the fixed input layout (plain decimal integers separated
  by single spaces and LFs) translates byte-wise into a JSON array, so
  the standard library's C JSON scanner parses every integer in one
  pass, roughly twice as fast as `map(int, data.split())` (kept as a
  fallback).
- **Graph:** roads are packed ints (`target << 20 | weight`) in
  per-node adjacency lists, built from stride slices of the parsed
  numbers.
- **Search:** one multi-source Dijkstra per map. Heap entries are
  packed ints (`distance << 13 | node`) handled by the C `_heapq`
  accelerator, avoiding a Python `heapq` compile on every run. Maps
  whose road lengths are all at most 16 switch to Dial's algorithm
  with a circular bucket array.
- **Early stop:** once every discovered node is settled, the rest of
  the queue is stale and undiscovered nodes are unreachable, so the
  search ends without relaxing the last settled node's roads.

Verified byte-identical on the kit's three public examples and
against a straightforward `heapq` Dijkstra on hundreds of random and
adversarial maps (zero-length and parallel roads, self-loops, dense
and sparse maps, unreachable parts, distances past 2^32).
