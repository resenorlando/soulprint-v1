"""Local, trusted-process overlap for the fictional prototype."""

from collections.abc import Iterable, Mapping
from hmac import digest


def blind(approved_ids: Iterable[str], session_key: bytes) -> frozenset[bytes]:
    return frozenset(digest(session_key, item.encode("utf-8"), "sha256") for item in approved_ids)


def discover(
    left: frozenset[bytes],
    right: frozenset[bytes],
    *,
    consent: tuple[bool, bool],
) -> int | None:
    return len(left & right) if all(consent) else None


def reveal_hooks(
    left: frozenset[bytes],
    right: frozenset[bytes],
    *,
    allowed_hooks: Mapping[str, str],
    session_key: bytes,
    consent: tuple[bool, bool],
) -> tuple[str, ...]:
    if not all(consent):
        return ()
    shared = left & right
    return tuple(
        label for item, label in allowed_hooks.items()
        if blind((item,), session_key) <= shared
    )
