import random

import pytest
from rattle_treeedit import tree_edit_batch


def test_units_and_order():
    a = ("a", [])
    b = ("b", [])
    root = ("root", [a, b])
    wrapper = ("root", [("parent", [a, b])])
    assert tree_edit_batch([]) == []
    assert tree_edit_batch(
        [
            (a, a),
            (a, ("different", [])),
            (root, ("root", [b, a])),
            (root, wrapper),
            (wrapper, root),
            (root, ("outer", [root])),
            (root, ("root", [a])),
            (("봄", ()), ("🌳", ())),
        ]
    ) == [0, 1, 2, 1, 1, 1, 1, 1]


def test_symmetric_and_repeated_labels():
    leaf = ("same", [])
    larger = ("same", [leaf, leaf, leaf])
    pairs = ((a, b) for a, b in ((leaf, larger), (larger, leaf), (larger, larger)))
    assert tree_edit_batch(pairs) == [3, 3, 0]


def test_against_two_reference_libraries():
    apted = pytest.importorskip("apted")
    zss = pytest.importorskip("zss")
    from apted.helpers import Tree

    rng = random.Random(125)

    def build():
        nodes = [
            (rng.choice(("one", "two", "가", "🍂")), [])
            for _ in range(rng.randrange(1, 11))
        ]
        for index in range(1, len(nodes)):
            nodes[rng.randrange(index)][1].append(nodes[index])
        return nodes[0]

    def convert(tree):
        return Tree(tree[0], *(convert(child) for child in tree[1]))

    def node(tree):
        return zss.Node(tree[0], [node(child) for child in tree[1]])

    pairs = [(build(), build()) for _ in range(96)]
    expected = [
        apted.APTED(convert(a), convert(b)).compute_edit_distance() for a, b in pairs
    ]
    assert expected == [
        int(zss.simple_distance(node(a), node(b), label_dist=lambda x, y: int(x != y)))
        for a, b in pairs
    ]
    assert tree_edit_batch(pairs) == expected


def test_tree_limits():
    leaf = ("leaf", [])
    chain = leaf
    for _ in range(255):
        chain = ("inner", [chain])
    assert tree_edit_batch([(chain, leaf), (chain, chain)]) == [255, 0]
    with pytest.raises(ValueError):
        tree_edit_batch([(("extra", [chain]), leaf)])
    comb = leaf
    for _ in range(127):
        comb = ("inner", [leaf, comb])
    with pytest.raises(ValueError, match="forest"):
        tree_edit_batch([(comb, comb)])
    cycle = ("cycle", [])
    cycle[1].append(cycle)
    with pytest.raises(ValueError):
        tree_edit_batch([(leaf, cycle)])


@pytest.mark.parametrize(
    "invalid", [None, "ab", (12, []), ("leaf", None), ("a", [3]), ("node",)]
)
def test_invalid_shape(invalid):
    with pytest.raises(TypeError):
        tree_edit_batch([(("root", []), invalid)])


def test_invalid_label():
    with pytest.raises(ValueError):
        tree_edit_batch([(("valid", []), ("", []))])


def test_reject_foreign_operation():
    import struct

    import pytest
    import rattle_treeedit as local

    with pytest.raises(local.InvalidInput):
        local._send(bytearray(struct.pack("<III", 9999, 0, 0)))
