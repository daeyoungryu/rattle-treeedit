"""Unit-cost edit distance between ordered labelled trees."""

from __future__ import annotations

import os
import struct
import subprocess
from collections.abc import Iterable
from pathlib import Path

_MAX_BYTES = 16 * 1024 * 1024


class InvalidInput(RuntimeError):
    """An input record failed validation in the worker."""


def _engine() -> Path:
    path = os.getenv("RATTLE_TREEEDIT_BIN")

    if path:
        return Path(path).resolve()
    name = "_rattle_treeedit_data"
    binary = Path(__file__).with_name(name) / "worker"
    if not binary.is_file():
        from importlib.metadata import distribution

        binary = Path(distribution("rattle-treeedit").locate_file(name)) / "worker"
    return binary


def _send(request: bytearray) -> bytes:
    if not request:
        return b""
    binary = _engine()
    if not binary.is_file():
        raise FileNotFoundError("Install the wheel or set RATTLE_TREEEDIT_BIN")
    run = subprocess.run(
        [str(binary)], check=False, input=request, capture_output=True, timeout=120
    )
    if run.returncode == 2:
        raise InvalidInput("Rattle worker failed with exit code 2")
    if run.returncode:
        raise RuntimeError(f"Rattle worker failed with exit code {run.returncode}")
    return run.stdout


_HEADER = struct.Struct("<III")
_MAX_NODES = 256
_MAX_CELLS = 32 * 1024 * 1024


def _encode(root, labels: dict[str, int]) -> tuple[list[int], int]:
    """Encode postorder labels and arities and count keyroot subtree sizes."""
    words: list[int] = []
    pending = [(root, True, -1)]
    work = 0
    seen = 0
    while pending:
        node, keyroot, before = pending.pop()
        if before >= 0:
            label, children = node
            words.extend((labels.setdefault(label, len(labels)), len(children)))
            if keyroot:
                work += len(words) // 2 - before
            continue
        if not isinstance(node, (list, tuple)) or len(node) != 2:
            raise TypeError("A node must be a pair (nonempty label, children)")
        label, children = node
        if not isinstance(label, str) or not isinstance(children, (list, tuple)):
            raise TypeError("Use string labels and lists or tuples of children")
        if not label:
            raise ValueError("Labels cannot be empty")
        seen += 1
        if seen + len(children) > _MAX_NODES:
            raise ValueError("A tree may contain at most 256 nodes")
        pending.append((node, keyroot, len(words) // 2))
        # The root and every non-first child are keyroots.
        for j in reversed(range(len(children))):
            pending.append((children[j], j != 0, -1))
    return words, work


def tree_edit_batch(pairs: Iterable[tuple[tuple, tuple]]) -> list[int]:
    """Unit-cost ordered tree distances for pairs of nested (label, children) nodes.

    A deletion promotes the deleted node's children in place. Insertion
    reverses that operation. Renaming replaces an entire label in one step.
    """
    request = bytearray()
    count = 0
    work = 0
    for left, right in pairs:
        labels: dict[str, int] = {}
        a, wa = _encode(left, labels)
        b, wb = _encode(right, labels)
        work += wa * wb
        if work > _MAX_CELLS:
            raise ValueError("Split the input to limit forest cells per batch")
        if len(request) + _HEADER.size + 4 * (len(a) + len(b)) > _MAX_BYTES:
            raise ValueError("Tree batch exceeds 16 MiB")
        request.extend(_HEADER.pack(19, len(a), len(b)))
        request.extend(struct.pack(f"<{len(a) + len(b)}I", *a, *b))
        count += 1
    if not count:
        return []
    try:
        raw = _send(request)
    except InvalidInput as exc:
        raise ValueError("Invalid tree record") from exc
    if len(raw) != count * 4:
        raise RuntimeError("Unexpected tree distance count")
    return list(struct.unpack(f"<{count}I", raw))


__all__ = ["tree_edit_batch"]
