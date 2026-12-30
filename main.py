"""The Forgotten House game entry point."""

# /// script
# dependencies = ["pygame.base", "numpy"]
# ///

import asyncio

import numpy  # noqa: F401  (lets the web build find it)
import pygame

from game.game import Game


async def main():
    await Game().run()


if __name__ == "__main__":
    asyncio.run(main())
