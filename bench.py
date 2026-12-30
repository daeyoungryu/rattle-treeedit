"""Ordered trees with repeated Unicode labels and nonuniform branching."""

from random import Random

import zss
from apted import APTED
from apted.helpers import Tree


def inputs(small: bool):
    rng = Random(39821)
    size, count = (4, 1) if small else (36, 4)

    def build():
        nodes = [
            (rng.choice(("api", "log", "태그", "div", "item", "set")), [])
            for _ in range(size)
        ]
        for i in range(1, size):
            nodes[rng.randrange(i)][1].append(nodes[i])
        return nodes[0]

    return [(build(), build()) for _ in range(count)]


def _node(t):
    return zss.Node(t[0], [_node(child) for child in t[1]])


def _tree(t):
    return Tree(t[0], *(_tree(child) for child in t[1]))


def reference(data):
    return [
        int(
            zss.simple_distance(_node(a), _node(b), label_dist=lambda x, y: int(x != y))
        )
        for a, b in data
    ]


def other(data):
    return [APTED(_tree(a), _tree(b)).compute_edit_distance() for a, b in data]


if __name__ == "__main__":
    from statistics import median
    from time import perf_counter_ns

    import pytest
    from rattle_treeedit import tree_edit_batch

    for small in (True, False):
        data = inputs(small)
        expected = reference(data)
        funcs = [reference, tree_edit_batch] + [
            globals()[key] for key in ["other", "baseline"] if key in globals()
        ]
        times = {f.__name__: [] for f in funcs}
        for i in range(13):
            for f in funcs if i % 2 else reversed(funcs):
                t = perf_counter_ns()
                answer = f(data)
                ms = (perf_counter_ns() - t) / 1e6
                if answer != expected:
                    assert answer == pytest.approx(expected, abs=1e-12, rel=1e-12)
                if i:
                    times[f.__name__].append(ms)
        print(
            "small" if small else "large",
            "median ms",
            {key: median(vals) for key, vals in times.items()},
        )
