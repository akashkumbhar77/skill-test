# /// script
# dependencies = [
#   "numpy",
#   "pygame-ce",
# ]
# ///
import asyncio
import platform
import time

import numpy
import pygame

from neonlife.spike import RateMeter, colorize, random_world, step

TEXT_COLOR = (230, 230, 255)
TEXT_BACKGROUND = (5, 5, 16)


async def main(max_frames: int | None = None) -> None:
    pygame.init()
    screen = pygame.display.set_mode((500, 500))
    font = pygame.font.Font(None, 24)
    world = random_world(500, 0.25, seed=1)
    surface = pygame.Surface((500, 500), 0, 32)
    rate = RateMeter()
    generation = 0
    step_ms = 0.0
    draw_ms = 0.0
    frames = 0
    while max_frames is None or frames < max_frames:
        if any(event.type == pygame.QUIT for event in pygame.event.get()):
            break
        started = time.perf_counter()
        world = step(world)
        now = time.perf_counter()
        step_ms = (now - started) * 1000
        generation += 1
        gens_per_second = rate.tick(now)

        started = time.perf_counter()
        pygame.surfarray.blit_array(surface, colorize(world).swapaxes(0, 1))
        screen.blit(surface, (0, 0))
        draw_ms = (time.perf_counter() - started) * 1000

        lines = [
            "grid 500x500",
            f"gen/s {gens_per_second:.1f}",
            f"generation {generation}",
            f"step {step_ms:.1f} ms  draw {draw_ms:.1f} ms",
            f"Python {platform.python_version()}  NumPy {numpy.__version__}"
            f"  pygame-ce {pygame.version.ver}",
        ]
        for line_number, line in enumerate(lines):
            text = font.render(line, True, TEXT_COLOR, TEXT_BACKGROUND)
            screen.blit(text, (8, 8 + line_number * 22))

        pygame.display.flip()
        frames += 1
        await asyncio.sleep(0)
    pygame.quit()


asyncio.run(main())
