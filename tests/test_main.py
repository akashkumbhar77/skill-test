import asyncio
import importlib
import sys
from types import ModuleType
from typing import Any

import pygame
import pytest


def import_main(monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    # Importing `main` runs `asyncio.run(main())`, so neutralise it during import only.
    monkeypatch.setattr(asyncio, "run", lambda coro: coro.close())
    sys.modules.pop("main", None)
    module = importlib.import_module("main")
    monkeypatch.undo()
    return module


def record_sleeps(monkeypatch: pytest.MonkeyPatch) -> list[float]:
    delays: list[float] = []
    original = asyncio.sleep

    async def sleep(delay: float) -> None:
        delays.append(delay)
        await original(delay)

    monkeypatch.setattr(asyncio, "sleep", sleep)
    return delays


def test_main_runs_frames_and_quits(monkeypatch: pytest.MonkeyPatch) -> None:
    module = import_main(monkeypatch)
    asyncio.run(module.main(max_frames=3))
    assert not pygame.get_init()


def test_main_sleeps_zero_once_per_frame(monkeypatch: pytest.MonkeyPatch) -> None:
    module = import_main(monkeypatch)
    delays = record_sleeps(monkeypatch)
    asyncio.run(module.main(max_frames=3))
    assert delays == [0, 0, 0]


def test_main_leaves_loop_on_quit_event(monkeypatch: pytest.MonkeyPatch) -> None:
    module = import_main(monkeypatch)
    delays = record_sleeps(monkeypatch)

    original_set_mode = pygame.display.set_mode

    def set_mode_then_quit(*args: Any, **kwargs: Any) -> pygame.Surface:
        screen = original_set_mode(*args, **kwargs)
        pygame.event.post(pygame.event.Event(pygame.QUIT))
        return screen

    monkeypatch.setattr(pygame.display, "set_mode", set_mode_then_quit)
    # max_frames bounds the run if QUIT is ignored, so the suite cannot hang.
    asyncio.run(module.main(max_frames=50))
    assert len(delays) <= 1
    assert not pygame.get_init()
