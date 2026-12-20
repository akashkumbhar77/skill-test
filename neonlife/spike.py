"""Throwaway F-00 code, replaced by neonlife/engine in F-01."""

from collections import deque

import numpy as np
import numpy.typing as npt

Ages = npt.NDArray[np.uint8]  # shape (height, width); 0 = dead, 1..255 = age

PALETTE: npt.NDArray[np.uint8] = np.zeros((256, 3), dtype=np.uint8)  # [0] is the background
PALETTE[0] = (5, 5, 16)
_ages = np.arange(1, 256, dtype=np.int32)
PALETTE[1:, 0] = _ages // 2  # newborn cells are cyan, old cells drift towards violet
PALETTE[1:, 1] = 255 - _ages
PALETTE[1:, 2] = 255

_OFFSETS: tuple[tuple[int, int], ...] = tuple(
    (d_row, d_col) for d_row in (-1, 0, 1) for d_col in (-1, 0, 1) if (d_row, d_col) != (0, 0)
)


def random_world(size: int, density: float, seed: int) -> Ages:
    return (np.random.default_rng(seed).random((size, size)) < density).astype(np.uint8)


def step(ages: Ages) -> Ages:
    alive = ages > 0
    alive_mask = alive.astype(np.uint8)
    neighbors = np.zeros(ages.shape, dtype=np.uint8)
    for offset in _OFFSETS:
        neighbors += np.roll(alive_mask, offset, axis=(0, 1))
    next_alive = (neighbors == 3) | (alive & (neighbors == 2))
    return np.where(next_alive, np.minimum(ages, 254) + 1, 0).astype(np.uint8)


def colorize(ages: Ages) -> npt.NDArray[np.uint8]:
    return PALETTE[ages]


class RateMeter:
    def __init__(self, window: float = 1.0) -> None:
        self._window = window
        self._times: deque[float] = deque()

    def tick(self, now: float) -> float:
        self._times.append(now)
        while len(self._times) > 2 and now - self._times[0] > self._window:
            self._times.popleft()
        elapsed = now - self._times[0]
        if len(self._times) < 2 or elapsed == 0:
            return 0.0
        return (len(self._times) - 1) / elapsed
