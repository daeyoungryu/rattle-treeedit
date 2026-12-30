# rattle-treeedit

Compute the minimum number of node insertions, deletions and label changes between ordered trees. This can help compare document outlines or syntax trees when sibling order matters. A deletion promotes the node's children in place. A rename costs one even when the labels differ in several characters.

```python
from rattle_treeedit import tree_edit_batch

a = ("section", [("title", []), ("paragraph", [])])
b = ("section", [("title", []), ("aside", [("paragraph", [])])])
assert tree_edit_batch([(a, b), (a, a)]) == [1, 0]
```

Each node is a pair of a nonempty string label and an ordered list or tuple of child nodes. The tree must have 1–256 nodes. The batch limit is 33,554,432 forest cells and 16 MiB encoded input. Shapes with many keyroots can hit the work limit before the node limit. Shared nodes count once per occurrence. The result is a list of integer distances in input order. This API excludes custom costs and edit scripts.

The worker uses the Zhang–Shasha forest recurrence. The three postconditions on `cost::best` cover selection of a minimum, including ties. The tests compare the surrounding traversal and distance results against ZSS with a binary label cost and APTED with default costs on 96 pairs. The small benchmark uses one pair of four-node trees and the larger one uses four pairs of 36-node trees. Both references convert the same nested inputs on every call.

## Install

Use Python 3.10 or newer on Linux x86-64 with AVX2. For a source build, install the [pinned rattleup toolchain](https://github.com/mikamika06/rattleup/releases/tag/rattle-3237c1496) and put its `bin` directory on PATH. The expected SHA-256 of `rattle-x86_64-linux.tar.zst` is `71fce15c5c67b74e81a5236d9e5d1a3018adb6ad7244cd82bafa6cd810b3d78f`. Use the compiler and standard library from this same unofficial distribution.

From this directory in a virtual environment, run

```sh
python -m pip install .
```

The wheel contains a dedicated worker and its notices. It requires neither the compiler nor any other Python package at runtime. Use batches of trusted local data. Each call that reaches the worker starts a fresh process. Small inputs can be faster in Python.

## Test

The test extra installs reference implementations. Use CPython 3.12 for these tests. Some reference libraries require a newer version than the runtime minimum.

```sh
python -m pip install '.[test]'
python -I -m pytest --import-mode=importlib -q test_api.py
```

The compiler checks 3 local postconditions in `main.rt`. The contracts apply to the annotated helpers. Tests cover the surrounding algorithm, Python conversion and worker protocol. The build runs `rattle-run --proved --release`. A successful build does not establish end-to-end correctness.

Run `python -I bench.py` after installing the test dependencies to compare the reference and installed worker on both bundled inputs. Each timed call includes the Python adapter and process startup.

This standalone distribution uses the binary protocol of [rattle-seqmetrics](https://github.com/daeyoungryu/rattle-seqmetrics/tree/d42950976fb83b676985e085d0d16c4b4dd2bd37). It has its own source, distribution name and executable. The project source is MIT licensed. Bundled runtime components retain their own notices.

## Runtime attribution

Rattle  
Copyright 2026 Anthropic PBC

This product includes software developed at Anthropic PBC.
