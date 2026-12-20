import numpy as np
import numpy.typing as npt
import pytest
from neonlife.spike import PALETTE, RateMeter, colorize, random_world, step

BLINKER = [(2, 1), (2, 2), (2, 3)]
BLOCK = [(1, 1), (1, 2), (2, 1), (2, 2)]
GLIDER = [(0, 1), (1, 2), (2, 0), (2, 1), (2, 2)]


def grid(size: int, cells: list[tuple[int, int]], age: int = 1) -> npt.NDArray[np.uint8]:
    ages = np.zeros((size, size), dtype=np.uint8)
    for row, col in cells:
        ages[row, col] = age
    return ages


def test_blinker_has_period_two() -> None:
    start = grid(5, BLINKER)
    once = step(start)
    assert np.array_equal(once > 0, grid(5, [(1, 2), (2, 2), (3, 2)]) > 0)
    assert np.array_equal(step(once) > 0, start > 0)


def test_block_is_still() -> None:
    world = grid(4, BLOCK)
    for _ in range(5):
        world = step(world)
        assert np.array_equal(world > 0, grid(4, BLOCK) > 0)


def test_glider_moves_diagonally_and_wraps_across_corner() -> None:
    size = 8
    start = np.roll(grid(size, GLIDER), (4, 4), axis=(0, 1))
    world = start
    for period in range(1, size + 1):
        for _ in range(4):
            world = step(world)
        assert np.array_equal(world > 0, np.roll(start, (period, period), axis=(0, 1)) > 0)


def test_neighbors_wrap_across_edges() -> None:
    world = grid(5, [(0, 4), (0, 0), (0, 1)])
    assert np.array_equal(step(world) > 0, grid(5, [(4, 0), (0, 0), (1, 0)]) > 0)


def test_empty_world_stays_empty() -> None:
    assert not step(grid(6, [])).any()


def test_age_at_birth_survival_and_death() -> None:
    result = step(grid(5, BLINKER, age=7))
    assert result[2, 2] == 8
    assert result[1, 2] == 1
    assert result[3, 2] == 1
    assert result[2, 1] == 0
    assert result[2, 3] == 0


@pytest.mark.parametrize("age", [254, 255])
def test_age_stays_at_cap(age: int) -> None:
    world = grid(4, BLOCK, age=age)
    for _ in range(3):
        world = step(world)
        assert np.array_equal(world, grid(4, BLOCK, age=255))


def test_step_returns_new_uint8_array_and_keeps_input() -> None:
    ages = grid(5, BLINKER, age=3)
    before = ages.copy()
    result = step(ages)
    assert result is not ages
    assert result.dtype == np.uint8
    assert result.shape == ages.shape
    assert np.array_equal(ages, before)


def test_random_world_is_seeded() -> None:
    first = random_world(32, 0.25, seed=7)
    assert first.shape == (32, 32)
    assert first.dtype == np.uint8
    assert np.array_equal(first, random_world(32, 0.25, seed=7))
    expected = (np.random.default_rng(7).random((32, 32)) < 0.25).astype(np.uint8)
    assert np.array_equal(first, expected)
    assert not np.array_equal(first, random_world(32, 0.25, seed=8))


@pytest.mark.parametrize(("density", "value"), [(0.0, 0), (1.0, 1)])
def test_random_world_density_extremes(density: float, value: int) -> None:
    world = random_world(16, density, seed=1)
    assert world.shape == (16, 16)
    assert np.all(world == value)


def test_palette_background_and_live_colors() -> None:
    assert PALETTE.shape == (256, 3)
    assert PALETTE.dtype == np.uint8
    assert tuple(PALETTE[0]) == (5, 5, 16)
    assert np.all(np.any(PALETTE[1:] != PALETTE[0], axis=1))


def test_colorize_maps_ages_through_palette() -> None:
    ages = np.arange(256, dtype=np.uint8).reshape(8, 32)
    image = colorize(ages)
    assert image.shape == (8, 32, 3)
    assert image.dtype == np.uint8
    assert np.array_equal(image, PALETTE[ages])


def test_rate_meter_first_tick_is_zero() -> None:
    assert RateMeter().tick(10.0) == 0.0


def test_rate_meter_zero_elapsed_is_zero() -> None:
    meter = RateMeter()
    meter.tick(1.0)
    assert meter.tick(1.0) == 0.0


def test_rate_meter_fast_ticks() -> None:
    meter = RateMeter()
    meter.tick(0.0)
    for i in range(1, 13):
        assert meter.tick(i * 0.25) == 4.0


def test_rate_meter_ticks_slower_than_window() -> None:
    meter = RateMeter()
    meter.tick(0.0)
    for i in range(1, 5):
        assert meter.tick(i * 2.0) == 0.5


def test_rate_meter_forgets_samples_outside_window() -> None:
    meter = RateMeter()
    for now in (0.0, 0.5, 1.0, 1.5):
        meter.tick(now)
    # 0.0 and 0.5 are older than the window, leaving 1.0, 1.5 and 1.75.
    assert meter.tick(1.75) == pytest.approx(8 / 3)
    for now in (2.0, 2.25, 2.5):
        meter.tick(now)
    assert meter.tick(2.75) == 4.0


def test_rate_meter_custom_window() -> None:
    meter = RateMeter(window=0.5)
    for now in (0.0, 1.0, 1.25):
        meter.tick(now)
    assert meter.tick(1.5) == 4.0
