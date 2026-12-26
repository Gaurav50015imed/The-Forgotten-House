"""The Forgotten House game entry point."""

# /// script
# dependencies = ["pygame.base"]
# ///

import asyncio

from game.game import Game


async def main():
    await Game().run()


if __name__ == "__main__":
    asyncio.run(main())
